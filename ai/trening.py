"""Trening AI planera na Twojej karcie graficznej (NVIDIA, CUDA).

Uczy dwa modele w zadanym czasie (domyślnie 30 min):
 1. model językowy (Qwen2.5-Instruct + LoRA) - pisze scenariusze draw-my-life, tytuły-haczyki i opisy z tagami
    w stylu Twoich filmów (dane: dane/scenariusze.jsonl),
 2. predyktor wyświetleń (multilingual-e5-small + regresja) - ocenia siłę tytułu na podstawie tysięcy krótkich
    filmów z YouTube (dane: dane/tytuly.jsonl).
Wynik (folder wynik/): planer-ai.gguf (do planera, działa na procesorze serwera), predyktor.zip, probki.txt.

Użycie:  python trening.py [--minuty 30] [--model auto|0.5b|1.5b|3b]
"""
import argparse, json, math, os, random, shutil, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DANE = os.path.join(HERE, 'dane')
SYSTEM = ('Jesteś scenarzystą kanału z Shortami „draw my life”: marka opowiada swoją historię w pierwszej osobie. '
          'Piszesz po polsku, krótko i z haczykiem na początku. Trzymasz się prawdziwych faktów.')
MODELS = {'0.5b': 'Qwen/Qwen2.5-0.5B-Instruct', '1.5b': 'Qwen/Qwen2.5-1.5B-Instruct', '3b': 'Qwen/Qwen2.5-3B-Instruct'}
ENCODER = os.environ.get('PLANER_AI_ENC') or 'intfloat/multilingual-e5-small'
T0 = time.time()
DEV = 'cuda'


def log(*a):
    m, s = divmod(int(time.time() - T0), 60)
    print(f'[{m:02d}:{s:02d}]', *a, flush=True)


def left(deadline):
    return deadline - time.time()


# ======================================================================= dane LLM
def first_sentence(t):
    i = t.find('Jestem')
    return t[:i].strip() if i > 0 else t.split('.')[0] + '.'


def polish(t):
    return any(c in t for c in 'ąćęłńśźżĄĆĘŁŃŚŹŻ') or any(w in t.lower().split() for w in ('jak', 'czy', 'się', 'nie', 'był', 'jest', 'to'))


def catchy_titles():
    """Najlepsze (względem wieku) polskie tytuły z YouTube - dodatkowa lekcja chwytliwych tytułów."""
    p = os.path.join(DANE, 'tytuly.jsonl')
    if not os.path.exists(p):
        return []
    rows = [json.loads(l) for l in open(p, encoding='utf-8')]
    rows = [r for r in rows if polish(r['title']) and r['days'] >= 1 and len(r['title']) < 100]
    for r in rows:
        r['s'] = math.log10(r['views'] + 1) - 0.6 * math.log10(r['days'] + 1)
    rows.sort(key=lambda r: -r['s'])
    top = rows[:max(1, len(rows) * 3 // 10)]
    return [(f"Wymyśl chwytliwy tytuł Shorta na temat: {r['q'].replace(' ciekawostki shorts', '').replace(' shorts', '')}.", r['title'])
            for r in top]


def llm_examples(rows):
    ex = catchy_titles()
    for r in rows:
        full = f"TYTUŁ: {r['tytul']}\nLEKTOR: {r['lektor']}\nOPIS:\n{r['opis']}"
        ex.append((f"Napisz scenariusz Shorta draw my life o marce: {r['marka']}.", full))
        ex.append((f"Wymyśl tytuł-haczyk i opis z tagami do Shorta. Tekst lektora:\n{r['lektor']}",
                   f"TYTUŁ: {r['tytul']}\nOPIS:\n{r['opis']}"))
        ex.append((f"Podaj pierwsze zdanie (haczyk) Shorta o marce {r['marka']}.", first_sentence(r['lektor'])))
    return ex


# ======================================================================= LLM
def train_llm(args, deadline, out):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup
    from peft import LoraConfig, get_peft_model

    rows = [json.loads(l) for l in open(os.path.join(DANE, 'scenariusze.jsonl'), encoding='utf-8')]
    random.Random(7).shuffle(rows)
    held, train_rows = rows[:5], rows[5:]
    name = os.environ.get('PLANER_AI_LLM') or MODELS[args.model]
    log('Model językowy:', name, f'| scenariuszy: {len(train_rows)} (+{len(held)} do sprawdzenia)')
    tok = AutoTokenizer.from_pretrained(name)
    bf16 = DEV == 'cpu' or torch.cuda.is_bf16_supported()
    dtype = torch.bfloat16 if bf16 else torch.float16
    model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=dtype if bf16 else torch.float32, device_map={'': 0} if DEV == 'cuda' else None)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type='CAUSAL_LM',
                                             target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj',
                                                             'gate_proj', 'up_proj', 'down_proj']))
    model.print_trainable_parameters()

    def encode(u, a):
        p = tok.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': u}],
                                    tokenize=False, add_generation_prompt=True)
        pi = tok(p, add_special_tokens=False)['input_ids']
        ai = tok(a + '<|im_end|>', add_special_tokens=False)['input_ids']
        ids = (pi + ai)[:896]
        return ids, ([-100] * len(pi) + ai)[:896]

    data = [encode(u, a) for u, a in llm_examples(train_rows)]
    batch, accum = 4, 2
    steps_ep = math.ceil(len(data) / (batch * accum))
    max_epochs = args.epoki
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=2e-4, weight_decay=0.0)
    sched = get_cosine_schedule_with_warmup(opt, 10, steps_ep * max_epochs)
    scaler = torch.amp.GradScaler(enabled=not bf16 and DEV == 'cuda')
    model.train()
    step, t_step = 0, None
    for ep in range(max_epochs):
        random.Random(ep).shuffle(data)
        tot, n = 0.0, 0
        for i in range(0, len(data), batch):
            chunk = data[i:i + batch]
            L = max(len(x[0]) for x in chunk)
            ids = torch.tensor([x[0] + [tok.pad_token_id] * (L - len(x[0])) for x in chunk], device=DEV)
            lab = torch.tensor([x[1] + [-100] * (L - len(x[1])) for x in chunk], device=DEV)
            att = torch.tensor([[1] * len(x[0]) + [0] * (L - len(x[0])) for x in chunk], device=DEV)
            with torch.autocast(DEV, dtype=dtype, enabled=DEV == 'cuda'):
                loss = model(input_ids=ids, attention_mask=att, labels=lab).loss / accum
            scaler.scale(loss).backward()
            tot += loss.item() * accum; n += 1
            if n % accum == 0:
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt); scaler.update(); opt.zero_grad(); sched.step(); step += 1
            if left(deadline) < 0:
                break
        log(f'  epoka {ep + 1}/{max_epochs}: loss {tot / max(n, 1):.3f} | zostało {max(0, left(deadline)) / 60:.1f} min')
        if left(deadline) < 0:
            log('  koniec czasu na model językowy')
            break

    # próbki na markach, których model nie widział
    model.eval()
    samples = []
    for r in held:
        p = tok.apply_chat_template([{'role': 'system', 'content': SYSTEM},
                                     {'role': 'user', 'content': f"Napisz scenariusz Shorta draw my life o marce: {r['marka']}."}],
                                    tokenize=False, add_generation_prompt=True)
        x = tok(p, return_tensors='pt').to(DEV)
        with torch.no_grad(), torch.autocast(DEV, dtype=dtype, enabled=DEV == 'cuda'):
            y = model.generate(**x, max_new_tokens=350, do_sample=True, temperature=0.8, top_p=0.9)
        samples.append(f"=== {r['marka']} (AI)\n{tok.decode(y[0][x['input_ids'].shape[1]:], skip_special_tokens=True)}\n"
                       f"--- oryginał\nTYTUŁ: {r['tytul']}\nLEKTOR: {r['lektor']}\n")
    open(os.path.join(out, 'probki.txt'), 'w', encoding='utf-8').write('\n'.join(samples))
    log('Próbki zapisane w wynik/probki.txt')

    log('Scalam LoRA z modelem…')
    hf = os.path.join(out, 'llm_hf')
    merged = model.merge_and_unload()
    merged = merged.to(torch.float16)
    merged.save_pretrained(hf, safe_serialization=True)
    tok.save_pretrained(hf)
    del model, merged
    if DEV == 'cuda':
        torch.cuda.empty_cache()
    return hf


def export_gguf(hf, out):
    """Konwersja do GGUF (q8_0) skryptem z llama.cpp - plik dla planera, działa na procesorze."""
    import io, urllib.request
    src = os.path.join(HERE, '.llama_cpp')
    if not os.path.exists(os.path.join(src, 'convert_hf_to_gguf.py')):
        log('Pobieram konwerter llama.cpp…')
        data = urllib.request.urlopen('https://codeload.github.com/ggml-org/llama.cpp/zip/refs/heads/master', timeout=300).read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            top = z.namelist()[0].split('/')[0]
            for n in z.namelist():
                if n.startswith((f'{top}/gguf-py/', f'{top}/convert_hf_to_gguf.py', f'{top}/conversion/')) and not n.endswith('/'):
                    p = os.path.join(src, n[len(top) + 1:])
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    open(p, 'wb').write(z.read(n))
    dst = os.path.join(out, 'planer-ai.gguf')
    env = dict(os.environ, PYTHONPATH=os.path.join(src, 'gguf-py') + os.pathsep + os.environ.get('PYTHONPATH', ''))
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(src, 'convert_hf_to_gguf.py'), hf, '--outfile', dst, '--outtype', 'q8_0'],
                       env=env)
    if r.returncode:
        raise RuntimeError('Konwersja do GGUF nieudana (szczegóły wyżej).')
    log(f'Gotowe: wynik/planer-ai.gguf ({os.path.getsize(dst) / 1e9:.2f} GB)')


# ======================================================================= predyktor
def latin(t):
    letters = [c for c in t if c.isalpha()]
    return letters and sum(c.isascii() or c in 'ąćęłńóśźżĄĆĘŁŃÓŚŹŻáéíóúüñçàèìòùäöß' for c in letters) / len(letters) > 0.9


def train_predictor(deadline, out):
    import numpy as np, torch
    from transformers import AutoModel, AutoTokenizer

    rows = [json.loads(l) for l in open(os.path.join(DANE, 'tytuly.jsonl'), encoding='utf-8')]
    rows = [r for r in rows if latin(r['title']) and r['days'] >= 1]
    t = np.array([math.log10(r['views'] + 1) for r in rows])
    a = np.array([math.log10(r['days'] + 1) for r in rows])
    b, c = np.polyfit(a, t, 1)                 # wyświetlenia rosną z wiekiem filmu - odejmujemy ten trend
    y = t - (b * a + c)
    mu, sd = float(y.mean()), float(y.std())
    y = (y - mu) / sd
    log(f'Predyktor: {len(rows)} tytułów, trend wieku: log10(wyśw) = {b:.2f}·log10(dni+1) + {c:.2f}')
    idx = list(range(len(rows)))
    random.Random(3).shuffle(idx)
    nv = min(max(50, len(idx) // 10), len(idx) // 2)
    val, tr = idx[:nv], idx[nv:]
    tok = AutoTokenizer.from_pretrained(ENCODER)
    enc = AutoModel.from_pretrained(ENCODER).to(DEV)

    class Reg(torch.nn.Module):
        def __init__(s):
            super().__init__(); s.enc = enc; s.head = torch.nn.Linear(enc.config.hidden_size, 1)

        def forward(s, input_ids, attention_mask):
            h = s.enc(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            m = attention_mask.unsqueeze(-1).to(h.dtype)
            return s.head((h * m).sum(1) / m.sum(1).clamp(min=1)).squeeze(-1)

    net = Reg().to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=3e-5, weight_decay=0.01)

    def batches(ix, bs):
        for i in range(0, len(ix), bs):
            j = ix[i:i + bs]
            x = tok(['query: ' + rows[k]['title'] for k in j], padding=True, truncation=True, max_length=48, return_tensors='pt')
            yield {k: v.to(DEV) for k, v in x.items() if k != 'token_type_ids'}, torch.tensor(y[j], dtype=torch.float32).to(DEV)

    def evaluate():
        net.eval(); ps = []
        with torch.no_grad():
            for x, _ in batches(val, 256):
                ps.append(net(**x).float().cpu().numpy())
        net.train()
        p = np.concatenate(ps)
        rank = lambda v: np.argsort(np.argsort(v))
        return float(np.corrcoef(rank(p), rank(y[val]))[0, 1])

    log(f'  przed treningiem: zgodność rankingu (Spearman) = {evaluate():.3f}')
    best, ep = -1, 0
    while (left(deadline) > 0 or ep == 0) and ep < 12:
        ep += 1
        random.Random(ep).shuffle(tr)
        for x, yt in batches(tr, 64):
            with torch.autocast(DEV, dtype=torch.bfloat16 if DEV == 'cpu' or torch.cuda.is_bf16_supported() else torch.float16, enabled=DEV == 'cuda'):
                loss = torch.nn.functional.mse_loss(net(**x).float(), yt)
            loss.backward(); opt.step(); opt.zero_grad()
            if left(deadline) < 0 and ep > 1:
                break
        s = evaluate()
        log(f'  epoka {ep}: Spearman (walidacja) = {s:.3f}')
        if s > best:
            best = s
            torch.save(net.state_dict(), os.path.join(out, '_pred.pt'))
    net.load_state_dict(torch.load(os.path.join(out, '_pred.pt')))
    net.eval().float().cpu()
    os.remove(os.path.join(out, '_pred.pt'))

    # rozkład ocen na zbiorze treningowym -> "siła tytułu" 0-100 w planerze
    ps = []
    with torch.no_grad():
        for i in range(0, len(tr), 256):
            j = tr[i:i + 256]
            x = tok(['query: ' + rows[k]['title'] for k in j], padding=True, truncation=True, max_length=48, return_tensors='pt')
            ps.append(net(x['input_ids'], x['attention_mask']).numpy())
    ps = np.sort(np.concatenate(ps))
    d = os.path.join(out, 'predyktor')
    os.makedirs(d, exist_ok=True)
    x = tok(['query: przykładowy tytuł'], return_tensors='pt')
    torch.onnx.export(net, (x['input_ids'], x['attention_mask']), os.path.join(d, 'model.onnx'),
                      input_names=['input_ids', 'attention_mask'], output_names=['score'],
                      dynamic_axes={'input_ids': {0: 'b', 1: 't'}, 'attention_mask': {0: 'b', 1: 't'}, 'score': {0: 'b'}},
                      opset_version=17, dynamo=False)
    tok.save_pretrained(d)
    json.dump({'trend_b': float(b), 'trend_c': float(c), 'mu': mu, 'sd': sd, 'spearman': best,
               'n': len(rows), 'pct': [float(v) for v in ps[np.linspace(0, len(ps) - 1, 101).astype(int)]]},
              open(os.path.join(d, 'predyktor.json'), 'w'))
    with zipfile.ZipFile(os.path.join(out, 'predyktor.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in os.listdir(d):
            z.write(os.path.join(d, f), f)
    shutil.rmtree(d)
    log(f'Gotowe: wynik/predyktor.zip (Spearman {best:.2f} - 0 to zgadywanie, 1 to idealny ranking)')


# ======================================================================= start
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minuty', type=float, default=30)
    ap.add_argument('--model', default='auto', choices=['auto', *MODELS])
    ap.add_argument('--epoki', type=int, default=6)
    ap.add_argument('--bez-gguf', action='store_true')
    ap.add_argument('--test-cpu', action='store_true', help='tylko sprawdzenie kodu na procesorze (kilka sekund nauki)')
    args = ap.parse_args()
    import torch
    global DEV
    if args.test_cpu:
        DEV = 'cpu'
    elif not torch.cuda.is_available():
        sys.exit('Nie widzę karty NVIDIA z CUDA. Zainstaluj sterowniki NVIDIA i uruchom start_trening.bat ponownie.')
    g = torch.cuda.get_device_properties(0) if DEV == 'cuda' else type('G', (), {'name': 'CPU (test)', 'total_memory': 0})
    vram = g.total_memory / 2 ** 30
    if args.model == 'auto':
        args.model = '1.5b' if vram >= 7 else '0.5b'   # 1.5B: dobry polski, a GGUF (~1,7 GB) zmieści się na serwerze
    log(f'Karta: {g.name}, {vram:.1f} GB VRAM | model: {args.model} | budżet: {args.minuty:.0f} min')
    out = os.path.join(HERE, 'wynik')
    os.makedirs(out, exist_ok=True)
    end = T0 + args.minuty * 60
    llm_deadline = T0 + args.minuty * 60 * 0.62
    hf = train_llm(args, llm_deadline, out)
    pred_deadline = min(end - 4 * 60, time.time() + args.minuty * 60 * 0.25)
    if os.path.exists(os.path.join(DANE, 'tytuly.jsonl')):
        train_predictor(pred_deadline, out)
    if not args.bez_gguf:
        export_gguf(hf, out)
    log('KONIEC. Wgraj do planera (zakładka AI → Model) pliki z folderu wynik: planer-ai.gguf i predyktor.zip')


if __name__ == '__main__':
    main()
