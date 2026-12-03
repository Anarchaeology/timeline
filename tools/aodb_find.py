# Look a name up in the game's own data (HARVEST/aodb/index.json, from aodb_index.py): who may use it.
#   python -I aodb_find.py HARVEST "Called Shot" ["another name" ...]
# Prints exact matches first, then names containing the words (the notes don't always use the game's full name:
# "Caterwaul Rifle" is "FDA Caterwaul 913"; nanos also appear as "Nano Crystal (...)", "Compiled Algorithm (...)").
# "open" = no profession or breed requirement. Current data only: not found here may still be on Auno (owner checks).
import sys, os, re, json, collections
harvest, names = sys.argv[1], sys.argv[2:]
idx = json.load(open(os.path.join(harvest, 'aodb', 'index.json'), encoding='utf-8'))
CLS = {1: 'weapon', 2: 'armour/perk', 3: 'implant', 5: 'spirit', 0: ''}     # item classes checked against known items; others print as numbers
def summary(entries):
    out = collections.Counter()
    for e in entries:
        who = ', '.join(e['profs'] + e['breeds']) or 'open'
        if e['t'] == 'perk line':
            lv = e['levels']; parts, prev, start = [], None, None
            for n in sorted(lv, key=int) + [None]:
                cur = None if n is None else ', '.join(lv[n][0] + lv[n][1]) or 'open'
                if cur != prev:
                    if prev is not None: parts.append(f'{start}-{last}: {prev}' if start != last else f'{start}: {prev}')
                    prev, start = cur, n
                last = n
            out[f'perk line ({"; ".join(parts)})'] += 1
        elif e.get('perk'):
            out[f'perk action, needs {e["perk"][0]} {e["perk"][1]}: {who}'] += 1
        else:
            kind = e['t'] if e['t'] == 'nano' else (e.get('tab') or CLS.get(e.get('cls'), f'item class {e.get("cls")}') or 'item')
            out[f'{kind}: {who}'] += 1
    return '; '.join(f'{k}' + (f' (x{v})' if v > 1 else '') for k, v in out.items())
def inner(n):      # "Nano Crystal (Riot Control)" -> "riot control"
    m = re.match(r'^[^()]*\((.+)\)\s*$', n); return m.group(1).strip() if m else None
for q in names:
    ql = q.strip().lower()
    print(f'== {q}')
    if ql in idx: print('  exact:', summary(idx[ql]))
    words = [w for w in re.findall(r"[\w'-]+", ql) if len(w) > 1]
    hits = [n for n in idx if n != ql and all(re.search(r'\b' + re.escape(w) + r'\b', n) for w in words)]
    hits.sort(key=lambda n: (0 if inner(n) and inner(n).lower().startswith(ql) else 1, len(n)))
    for n in hits[:15]: print(f'  {n}: {summary(idx[n])}')
    if len(hits) > 15: print(f'  ... {len(hits) - 15} more containing those words')
    if ql not in idx and not hits: print('  not found in the current game data')
