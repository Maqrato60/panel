import sys, os, runpy
name = sys.argv[1]
sys.argv = ['x', '/dev/null', f'{name}_voice.mp3', f'{name}_words.json']
os.environ['FILM'] = name
import dml_spec
def fake(n, lst):
    lst = sorted(lst, key=lambda x: x[0])
    total = dml_spec.TOTAL
    for i, (st, dr, h) in enumerate(lst):
        end = lst[i + 1][0] if i + 1 < len(lst) else total
        bad = [round(it[2], 2) for it in dr.items if not (st - 0.05 <= it[2] < end - 0.3)]
        late = max((it[2] + it[3] for it in dr.items), default=st)
        print(f'{n:10s} scena {i} {st:5.2f}-{end:5.2f}' + (f'  POZA: {bad}' if bad else '') + (f'  koniec rys {late:.2f}>{end:.2f}' if late > end else ''))
dml_spec.run = fake
runpy.run_path('films.py', run_name='__main__')
