"""Zbiera z repo Twoje scenariusze draw-my-life (tekst lektora + tytuł + opis) do ai/dane/scenariusze.jsonl.
Użycie: python ai/zbuduj_dane.py"""
import importlib.util, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DML = os.path.join(ROOT, 'draw-my-life')


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---- teksty lektora
texts = {}
for f in os.listdir(DML):
    if f.endswith('_words.json'):
        w = json.load(open(os.path.join(DML, f), encoding='utf-8'))
        texts[f[:-11]] = ' '.join(x['text'] for x in w if x.get('type') == 'word')
for s in ('seria3', 'seria4'):
    texts.update(load(os.path.join(DML, s, 'texts.py'), f't_{s}').T)

# ---- tytuły i opisy
meta = {}
md = open(os.path.join(ROOT, 'filmy-do-wrzucenia.md'), encoding='utf-8').read()
for block in re.split(r'\n## ', md)[1:]:
    slug = re.search(r'`(\w+)-draw-my-life\.mp4`', block)
    title = re.search(r'\*\*Tytuł:\*\*\s*(.+)', block)
    desc = re.search(r'\*\*Opis:\*\*\s*\n(.+?)(?:\n\n|\Z)', block, re.S)
    if slug and title:
        meta[slug.group(1)] = {'tytul': title.group(1).strip(), 'opis': desc.group(1).strip() if desc else ''}
for it in json.load(open(os.path.join(ROOT, 'kolejka', 'kolejka.json'), encoding='utf-8')):
    meta[it['file'].split('-draw')[0]] = {'tytul': it['title'], 'opis': it['description']}
for slug, name, title, desc, q, tags in load(os.path.join(DML, 'seria4', 'meta.py'), 'meta4').M:
    meta[slug] = {'tytul': title, 'opis': f'{desc}\n{q} 👇\n{tags} #shorts', 'nazwa': name}
meta['pringles'] = {'tytul': 'Twórcę Pringles pochowano… W PUSZCE?! 🥫', 'nazwa': 'Pringles',
                    'opis': 'Fredric Baur wymyślił chipsy w jednym kształcie i tubę do nich. Gdy zmarł w 2008, rodzina pochowała '
                            'część jego prochów w puszce Pringles – tak chciał.\nTwoja ulubiona marka chipsów? 👇\n'
                            '#pringles #chipsy #drawmylife #ciekawostki #historia #shorts'}

out, missing = [], []
for slug, t in sorted(texts.items()):
    m = re.search(r'Jestem ([^.]+)\.', t)
    marka = (meta.get(slug, {}).get('nazwa') or (m.group(1) if m else slug)).strip()
    if slug not in meta:
        missing.append(slug)
        continue
    out.append({'slug': slug, 'marka': marka, 'tytul': meta[slug]['tytul'], 'lektor': t.strip(), 'opis': meta[slug]['opis']})
os.makedirs(os.path.join(ROOT, 'ai', 'dane'), exist_ok=True)
with open(os.path.join(ROOT, 'ai', 'dane', 'scenariusze.jsonl'), 'w', encoding='utf-8') as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(out), 'scenariuszy; bez tytułu/opisu:', missing)
