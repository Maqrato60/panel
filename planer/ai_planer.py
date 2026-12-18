"""AI planera: model językowy (GGUF, llama.cpp na procesorze) + predyktor wyświetleń (ONNX).
Modele trenuje ai/trening.py na karcie graficznej; admin wgrywa je w zakładce AI."""
import json, math, os, re, threading, zipfile

import db

AI_DIR = os.path.join(db.DATA_DIR, "ai")
GGUF = os.path.join(AI_DIR, "planer-ai.gguf")
PRED = os.path.join(AI_DIR, "predyktor")
SYSTEM = ('Jesteś scenarzystą kanału z Shortami „draw my life”: marka opowiada swoją historię w pierwszej osobie. '
          'Piszesz po polsku, krótko i z haczykiem na początku. Trzymasz się prawdziwych faktów.')

_lock = threading.Lock()
_llm = _pred = None


def status():
    try:
        import llama_cpp  # noqa: F401
        has_llama = True
    except ImportError:
        has_llama = False
    try:
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
        has_onnx = True
    except ImportError:
        has_onnx = False
    meta = {}
    try:
        meta = json.load(open(os.path.join(PRED, "predyktor.json")))
    except (OSError, ValueError):
        pass
    return {"llm": os.path.exists(GGUF), "llm_gb": round(os.path.getsize(GGUF) / 1e9, 2) if os.path.exists(GGUF) else 0,
            "pred": os.path.exists(os.path.join(PRED, "model.onnx")), "spearman": meta.get("spearman"), "n": meta.get("n"),
            "has_llama": has_llama, "has_onnx": has_onnx}


# ---------------------------------------------------------------- wgrywanie
def save_gguf(f):
    os.makedirs(AI_DIR, exist_ok=True)
    head = f.stream.read(4)
    if head != b"GGUF":
        raise ValueError("To nie jest plik GGUF (planer-ai.gguf z folderu wynik).")
    tmp = GGUF + ".tmp"
    with open(tmp, "wb") as out:
        out.write(head)
        while True:
            b = f.stream.read(8 << 20)
            if not b:
                break
            out.write(b)
    global _llm
    with _lock:
        _llm = None
        os.replace(tmp, GGUF)


def save_pred(f):
    os.makedirs(AI_DIR, exist_ok=True)
    tmp = os.path.join(AI_DIR, "predyktor.zip.tmp")
    f.save(tmp)
    try:
        with zipfile.ZipFile(tmp) as z:
            names = set(z.namelist())
            if not {"model.onnx", "tokenizer.json", "predyktor.json"} <= names:
                raise ValueError("W zipie brakuje model.onnx, tokenizer.json albo predyktor.json.")
            new = PRED + ".new"
            os.makedirs(new, exist_ok=True)
            for n in ("model.onnx", "tokenizer.json", "predyktor.json"):
                with z.open(n) as src, open(os.path.join(new, n), "wb") as dst:
                    dst.write(src.read())
    except zipfile.BadZipFile:
        raise ValueError("To nie jest poprawny plik predyktor.zip.")
    finally:
        os.remove(tmp)
    global _pred
    with _lock:
        _pred = None
        import shutil
        shutil.rmtree(PRED, ignore_errors=True)
        os.replace(new, PRED)


# ---------------------------------------------------------------- predyktor
def _load_pred():
    global _pred
    if _pred is None:
        import onnxruntime as ort
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(os.path.join(PRED, "tokenizer.json"))
        meta = json.load(open(os.path.join(PRED, "predyktor.json")))
        sess = ort.InferenceSession(os.path.join(PRED, "model.onnx"), providers=["CPUExecutionProvider"])
        _pred = (tok, sess, meta)
    return _pred


def score(titles):
    """Siła tytułów: 0-100 (percentyl wśród tysięcy Shortów) + szacowane wyświetlenia po 7 dniach."""
    import numpy as np
    tok, sess, meta = _load_pred()
    enc = [tok.encode("query: " + t).ids[:48] for t in titles]
    L = max(len(e) for e in enc)
    ids = np.array([e + [0] * (L - len(e)) for e in enc], dtype=np.int64)
    att = np.array([[1] * len(e) + [0] * (L - len(e)) for e in enc], dtype=np.int64)
    raw = sess.run(None, {"input_ids": ids, "attention_mask": att})[0].reshape(-1)
    pct = meta["pct"]
    out = []
    for t, r in zip(titles, raw):
        p = sum(1 for v in pct if v <= r) - 1
        y = r * meta["sd"] + meta["mu"] + meta["trend_b"] * math.log10(8) + meta["trend_c"]
        out.append({"title": t, "score": max(0, min(100, p)), "views7": int(10 ** y)})
    return out


# ---------------------------------------------------------------- model językowy
def _load_llm():
    global _llm
    if _llm is None:
        from llama_cpp import Llama
        _llm = Llama(model_path=GGUF, n_ctx=2048, n_threads=max(1, (os.cpu_count() or 2)), verbose=False)
    return _llm


def _chat(user, max_tokens=420, temperature=0.8, n=1):
    llm = _load_llm()
    outs = []
    for _ in range(n):
        r = llm.create_chat_completion(messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                                       max_tokens=max_tokens, temperature=temperature, top_p=0.9, repeat_penalty=1.1)
        outs.append(r["choices"][0]["message"]["content"].strip())
    return outs


def _fields(text):
    f = {}
    for key, nxt in (("TYTUŁ", "LEKTOR|OPIS"), ("LEKTOR", "OPIS"), ("OPIS", "$^")):
        m = re.search(rf"{key}:\s*(.*?)(?=\n(?:{nxt}):|\Z)", text, re.S)
        if m:
            f[key.lower().replace("ł", "l")] = m.group(1).strip()
    return f


def scenariusz(marka):
    with _lock:
        text = _chat(f"Napisz scenariusz Shorta draw my life o marce: {marka}.")[0]
    f = _fields(text)
    f.setdefault("tytul", "")
    f.setdefault("lektor", text if not f else "")
    f.setdefault("opis", "")
    if f["tytul"] and os.path.exists(os.path.join(PRED, "model.onnx")):
        f["ocena"] = score([f["tytul"]])[0]
    return f


def tytuly(tresc, n=5):
    """n propozycji tytułu (z opisem) do treści filmu, posortowanych wg predyktora."""
    with _lock:
        outs = _chat(f"Wymyśl tytuł-haczyk i opis z tagami do Shorta. Tekst lektora:\n{tresc}",
                     max_tokens=220, temperature=1.0, n=n)
    props, seen = [], set()
    for o in outs:
        f = _fields(o)
        t = f.get("tytul") or o.split("\n")[0]
        if t and t not in seen:
            seen.add(t)
            props.append({"title": t, "opis": f.get("opis", "")})
    if props and os.path.exists(os.path.join(PRED, "model.onnx")):
        for p, s in zip(props, score([p["title"] for p in props])):
            p.update(score=s["score"], views7=s["views7"])
        props.sort(key=lambda p: -p["score"])
    return props
