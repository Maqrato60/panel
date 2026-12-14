"""Buduje kolejka/kolejka.json (dla łącznika w planerze) z pliku filmy-do-wrzucenia.md.
Bierze tylko wpisy, które mają datę w nagłówku: '## N. Nazwa (dzień DD.MM[.RRRR], GG:MM) – `plik.mp4`'."""
import json, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
md = open(os.path.join(ROOT, 'filmy-do-wrzucenia.md'), encoding='utf-8').read()
H = re.compile(r'^## \d+\. (.+?) \(\S+ (\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?, (\d{1,2}):(\d{2})\) – `([^`]+)`', re.M)
DEFAULT_YEAR = {12: 2026, 1: 2027}
items = []
OD = (2026, 12, 19)   # wcześniejsze filmy (seria 1) planowałeś ręcznie
heads = list(H.finditer(md))
for i, m in enumerate(heads):
    body = md[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(md)]
    body = body.split('\n---')[0]
    title = re.search(r'\*\*Tytuł:\*\* (.+)', body).group(1).strip()
    desc = body.split('**Opis:**', 1)[1].strip()
    d, mo = int(m.group(2)), int(m.group(3))
    y = int(m.group(4) or DEFAULT_YEAR.get(mo, 2026))
    f = m.group(7)
    if (y, mo, d) < OD:
        continue
    if not os.path.exists(os.path.join(ROOT, f)):
        raise SystemExit(f'brak pliku {f}')
    items.append({'id': f'{os.path.splitext(f)[0]}-{y}-{mo:02d}-{d:02d}', 'file': f, 'title': title, 'description': desc,
                  'publish_at': f'{y}-{mo:02d}-{d:02d}T{int(m.group(5)):02d}:{m.group(6)}'})
json.dump(items, open(os.path.join(ROOT, 'kolejka', 'kolejka.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(len(items), 'wpisów;', items[0]['publish_at'], '…', items[-1]['publish_at'])
