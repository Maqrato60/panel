import sys, os, runpy
name = sys.argv[1]
sys.argv = ['x', '/dev/null', f'{name}_voice.mp3', f'{name}_words.json']
os.environ['FILM'] = name
import dml_spec
from dml_spec import raw_at, wt
probs = []
def whens(it):
    k = it[0]
    return it[{'T': 2, 'Y': 2, 'D': 1, 'M': 3, 'I': 5, 'A': 4, 'X': 5}[k]]
def chk(name_, col, hook_lines, hook_items, sub, scenes, under=None):
    tt = wt(os.environ.get('DML_KW_TITLE','Jestem'))
    for it in hook_items:
        try:
            t = raw_at(whens(it))
            if t > tt: probs.append(f'hook {it[:2]} after title ({t:.1f}>{tt:.1f})')
        except KeyError as e: probs.append(f'hook missing {e}')
    starts = []
    for w, items in scenes:
        try: st = raw_at(w)
        except KeyError as e: probs.append(f'scene key missing {e}'); continue
        if st < tt: probs.append(f'scene key {w} before title ({st:.1f}<{tt:.1f})')
        starts.append((st, w, items))
    starts.sort(key=lambda x: x[0])
    for i, (st, w, items) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else dml_spec.TOTAL
        for it in items:
            try: t = raw_at(whens(it))
            except KeyError as e: probs.append(f'{w}: missing {e}'); continue
            if not (st - 0.4 <= t <= end): probs.append(f'{w}: {it[0]} {it[1] if it[0] in "TI" else ""} at {t:.1f} not in {st:.1f}-{end:.1f}')
    for a, b in zip(starts, starts[1:]):
        if b[0] - a[0] < 1.2: probs.append(f'scene {a[1]} too short {b[0]-a[0]:.1f}')
dml_spec.film = chk
g = runpy.run_path('films.py', run_name='notmain')
g['film'] = chk
f_, L_ = name.rsplit('_', 1)
g[f_](L_)
print(name, 'OK' if not probs else '\n  ' + '\n  '.join(probs))
