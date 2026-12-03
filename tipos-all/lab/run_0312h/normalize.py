"""Raw TIPOS GetForDate dumps -> clean per-game JSON (oldest first)."""
import json, ast, sys
def L(v):
    if v is None: return None
    if isinstance(v, str):
        v = v.strip()
        if v.startswith('['): v = ast.literal_eval(v)
        elif v == '' or v == 'None': return None
        else: return int(v)
    if isinstance(v, list): return [int(x) for x in v]
    return int(v)
for g in ('Loto5z35', 'Loto', 'VsetkoAleboNic', 'ExtraVyplata', 'Euromiliony', 'Eurojackpot'):
    raw = json.load(open(f'data/{g}_raw.json')); out = []
    for r in raw:
        x = r['raw']
        if not x: continue
        if g == 'Loto':
            o1, o2 = L(x.get('ZrebovanieTah1')), L(x.get('ZrebovanieTah2'))
            if not o1: continue
            rec = {'date': r['date'], 'day': x.get('SKDay'), 'main': sorted(o1), 'order': o1, 'extra': L(x.get('ZrebovanieTah1Add')),
                   'draw2': {'main2': sorted(o2) if o2 else None, 'order2': o2, 'extra2': L(x.get('ZrebovanieTah2Add'))}}
        else:
            o = L(x.get('Zrebovanie'))
            if not o: continue
            rec = {'date': r['date'], 'day': x.get('SKDay'), 'main': sorted(o), 'order': o, 'extra': L(x.get('ZrebovanieAdd'))}
        rec['joker'] = L(x.get('ZrebovanieJoker'))
        out.append(rec)
    out.sort(key=lambda r: r['date'])
    json.dump(out, open(f'data/{g}.json', 'w'))
    print(g, len(out), out[0]['date'], out[-1]['date'], 'joker' if any(r['joker'] for r in out) else '', out[-1]['main'], out[-1]['extra'])
