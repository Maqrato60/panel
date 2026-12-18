"""Zbiera (tytuł, wyświetlenia, wiek, długość) krótkich filmów z publicznych wyników wyszukiwania YouTube."""
import json, re, sys, time, urllib.parse, urllib.request
OUT, Q = sys.argv[1], sys.argv[2:]
seen = {}
try:
    for l in open(OUT, encoding='utf-8'):
        r = json.loads(l); seen[r['id']] = r
except OSError:
    pass
unit = {'sekund': 1/86400, 'minut': 1/1440, 'godzin': 1/24, 'dzień': 1, 'dni': 1, 'tydzień': 7, 'tygodni': 7, 'tygodnie': 7,
        'miesiąc': 30, 'miesiące': 30, 'miesięcy': 30, 'rok': 365, 'lata': 365, 'lat': 365}
def walk(o):
    if isinstance(o, dict):
        if 'videoRenderer' in o: yield o['videoRenderer']
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
def secs(s):
    p = [int(x) for x in s.split(':')]; t = 0
    for x in p: t = t * 60 + x
    return t
added = 0
for q in Q:
    url = 'https://www.youtube.com/results?search_query=' + urllib.parse.quote(q) + '&sp=EgQQARgB'
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'pl-PL,pl;q=0.9'}), timeout=25).read().decode('utf-8', 'replace')
        i = h.index('var ytInitialData = ') + len('var ytInitialData = ')
        data = json.JSONDecoder().raw_decode(h[i:])[0]
    except Exception as e:
        print('ERR', q, e); continue
    for v in walk(data):
        try:
            vid = v['videoId']; title = ''.join(r['text'] for r in v['title']['runs'])
            vc = v['viewCountText'].get('simpleText') or ''.join(r['text'] for r in v['viewCountText']['runs'])
            age = v['publishedTimeText']['simpleText']; ln = secs(v['lengthText']['simpleText'])
        except (KeyError, ValueError):
            continue
        if vid in seen or ln > 180: continue
        m = re.match(r'([\d\s\u00a0]+) wy', vc); a = re.match(r'(?:Transmisja.*?)?(\d+) (\w+) temu', age)
        if not m or not a: continue
        d = next((int(a.group(1)) * x for k, x in unit.items() if a.group(2).startswith(k)), None)
        if d is None: continue
        seen[vid] = {'id': vid, 'title': title, 'views': int(re.sub(r'\D', '', m.group(1))), 'days': d, 'len': ln, 'q': q}
        added += 1
    time.sleep(1.0)
with open(OUT, 'w', encoding='utf-8') as f:
    for r in seen.values(): f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('dodano', added, 'razem', len(seen))
