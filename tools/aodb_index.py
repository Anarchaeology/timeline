# An index of the live client's items, nanos and perks by name, for checking tags against the game's own data (owner,
# 1 Dec 2026: "we do have TinkerParse locally"). Current data only: something since removed may be on Auno and not here,
# and the owner settles those.
#   python -I aodb_index.py HARVEST
# Reads HARVEST/aodb/records.jsonl (items and nanos, from tools/aodb_export) and HARVEST/aodb/perks_raw.tsv (perk
# records, hex); writes HARVEST/aodb/index.json: lowercased name -> list of entries
#   {t: item|nano|perk line, id, ql, cls (ItemClass: 1 weapon tab, 2 armour, ...), tab (weapon tab only: 'weapon' for
#    hand items, else 'utility (HUD/util/belt/NCU)', from the Slot bits), profs: [...], breeds: [...],
#    perk: [line, level] for a perk action (what it needs trained)}.
# Perk record layout (9 little-endian int32): type, id, ?, perk item id (its name is the line's), previous level's id,
# breed bits, profession bits, ?, ?. Who may train a level is read from that level's perk item (its Wear requirement:
# professions, breed, character level), not from the record's bits, which disagree with the game (owner, 1 Dec 2026:
# Meta-Physicists use Bring the Pain, Blunt Mastery 8; the bits say Enforcer only from level 5).
import sys, os, json, struct, collections
harvest = sys.argv[1]
D = os.path.join(harvest, 'aodb')
PROF = {1: 'Soldier', 2: 'Martial Artist', 3: 'Engineer', 4: 'Fixer', 5: 'Agent', 6: 'Adventurer', 7: 'Trader', 8: 'Bureaucrat',
        9: 'Enforcer', 10: 'Doctor', 11: 'Nano-Technician', 12: 'Meta-Physicist', 14: 'Keeper', 15: 'Shade'}
BREED = {1: 'Solitus', 2: 'Opifex', 3: 'Nanomage', 4: 'Atrox'}
ALL = set(PROF.values())
recs = [json.loads(l) for l in open(os.path.join(D, 'records.jsonl'), encoding='utf-8')]
item_name = {r['id']: r['name'] for r in recs if r['t'] == 'item'}
item_acts = {r['id']: r['acts'] for r in recs if r['t'] == 'item'}
def reqs(acts, kinds=('Use', 'Wield', 'Wear', 'UseItemOnItem')):
    profs, breeds, needs = set(), set(), None
    for a in acts:
        if a['a'] not in kinds: continue
        for v1, v2, op, stat in a['c']:
            if op == 'StatEqual' and stat in ('Profession', 'VisualProfession') and v2 in PROF: profs.add(PROF[v2])
            if op == 'StatEqual' and stat == 'Breed' and v2 in BREED: breeds.add(BREED[v2])
            if op == 'PerkTrained': needs = v2
    return profs, breeds, needs
# --- perks: line name and level for every perk id ---
perk = {}
for l in open(os.path.join(D, 'perks_raw.tsv')):
    i, h = l.split()
    f = struct.unpack('<9i', bytes.fromhex(h))
    ps, bs, _ = reqs(item_acts.get(f[3], []), ('Wear',))
    perk[f[1]] = dict(line=item_name.get(f[3], f'perk {f[1]}'), prev=f[4], profs=sorted(ps), breeds=sorted(bs), from_item=f[3] in item_acts)
def level(pid):
    n, p = 1, perk[pid]['prev']
    while p in perk: n, p = n + 1, perk[p]['prev']
    return n
for pid in perk: perk[pid]['level'] = level(pid)
def who(profs, breeds):
    return ([] if set(profs) >= ALL else sorted(profs)), sorted(breeds)
# --- items and nanos: profession and breed requirements on using, wielding or wearing ---
idx = collections.defaultdict(list)
for r in recs:
    profs, breeds, needs = reqs(r['acts'])
    if needs not in perk: needs = None
    e = dict(t=r['t'], id=r['id'], ql=r['stats'].get('Level'), cls=r['stats'].get('ItemClass'))
    if e['cls'] == 1:   # the weapon tab (owner): hands hold weapons; HUD, Util, belt and NCU slots hold utilities
        sl = r['stats'].get('Slot') or 0
        if sl & (1 << 6 | 1 << 8): e['tab'] = 'weapon'
        else:
            e['tab'] = 'utility (' + ', '.join(n for n, m in [('HUD', 1 << 1 | 1 << 2 | 1 << 15), ('util', 7 << 3), ('belt', 1 << 7), ('NCU', 63 << 9)] if sl & m) + ')'
    if needs:
        p = perk[needs]
        e['perk'] = [p['line'], p['level']]
        profs, breeds = set(p['profs']), set(p['breeds'])
    e['profs'], e['breeds'] = who(profs, breeds)
    idx[r['name'].strip().lower()].append(e)
lines = collections.defaultdict(dict)
for pid, p in perk.items(): lines[p['line']][p['level']] = p
for name, lv in lines.items():
    e = dict(t='perk line', levels={n: who(p['profs'], p['breeds']) for n, p in sorted(lv.items())})
    allp = sorted({x for n in lv.values() for x in n['profs']}); allb = sorted({x for n in lv.values() for x in n['breeds']})
    e['profs'], e['breeds'] = who(allp, allb)
    idx[name.strip().lower()].append(e)
json.dump(idx, open(os.path.join(D, 'index.json'), 'w', encoding='utf-8'))
print(len(idx), 'names;', len(perk), 'perk levels in', len(lines), 'lines;', sum(1 for p in perk.values() if not p['from_item']), 'levels without a perk item')
