# A local review page for the profession tags (owner, 1 Dec 2026): what the readers tagged, by profession, and the
# names they guessed at or couldn't place, to be settled once each.
#   python -I tag_review.py HARVEST SITE OUT
# Reads HARVEST/tags/lines.tsv, HARVEST/tags/results/batch_*.tsv and results/names_to_resolve.tsv; writes OUT/index.html
# (review/tags: kept out of SITE, the published docs/ folder), linking into the built site in SITE.
import sys, os, re, csv, glob, html, collections
harvest, site, out = sys.argv[1:4]
UP = os.path.relpath(site, out).replace(os.sep, '/') + '/'     # from the review page to the built site
esc = html.escape
lines = {r['id']: r for r in csv.DictReader(open(os.path.join(harvest, 'tags', 'lines.tsv'), encoding='utf-8'), delimiter='\t')}
tags = {}
for f in [os.path.join(harvest, 'tags', 'professions.tsv')]:     # the readers' tags with the owner's rulings (tags_merge.py)
    for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'):
        tags[r['id']] = dict(ps=[p.strip() for p in r['professions'].split(';') if p.strip()], conf=r['confidence'].strip(), reason=r['reason'].strip())
key = lambda i: ([int(x) for x in i.split('/')[0].split('.')], int(i.split('/')[1]), int(i.split('/')[2]))
def text_html(t): return esc(re.sub(r'\*\*|^\s*(-- |- |\* |o (?=[A-Z"/])|§ |-(?=[A-Z"]))', '', t))     # the marks plain_pages.MARK shows as items
# --- names to settle ---
names = list(csv.DictReader(open(os.path.join(harvest, 'tags', 'results', 'names_to_resolve.tsv'), encoding='utf-8'), delimiter='	'))
_lk = os.path.join(harvest, 'tags', 'results', 'lookup_names.tsv')
look = {r['name']: r for r in csv.DictReader(open(_lk, encoding='utf-8'), delimiter='	')} if os.path.exists(_lk) else {}
ORDER = {'ambiguous': 0, 'not found': 1, '': 2, 'shared': 3, 'clear': 4}
def verdict(n): return (look.get(n['name']) or {}).get('verdict', '')
rows = []
for n in sorted(names, key=lambda n: (ORDER.get(verdict(n), 2), n['name'].lower())):
    rx = re.compile(re.escape(n['name']), re.I)
    hits = sorted([i for i, l in lines.items() if rx.search(l['text'])], key=key)
    ex = lines[hits[0]] if hits else None
    lk = look.get(n['name']) or {}
    guess = n.get("agents' guess") or ''
    found = lk.get('professions') or ''
    differs = ' class="differs"' if lk.get('verdict') in ('clear', 'shared') and found and guess and set(guess.split('; ')) != set(found.split(';')) else ''
    ev = f' <a href="{esc(lk["evidence"])}">source</a>' if lk.get('evidence', '').startswith('http') else ''
    rows.append(f'<tr{differs}><td><b>{esc(n["name"])}</b></td><td>{esc(lk.get("verdict", "not looked up"))}</td>'
                f'<td>{esc(found.replace(";", ", "))}</td><td>{esc(guess)}</td><td class="why">{esc(lk.get("note") or n.get("note") or "")}{ev}</td>'
                f'<td>{len(hits)}</td><td>{f"<a href={UP}v/{esc(ex["version"])}.html>{esc(ex["version"])}</a> " + text_html(ex["text"])[:140] if ex else ""}</td></tr>')
c_v = collections.Counter(verdict(n) or 'not looked up' for n in names)
names_html = ('<h2 id="names">Names</h2><p class="why">Nanos, perks, research procs, pets and items the readers guessed at or couldn&#39;t '
              f'place, looked up on AOGalaxy: {c_v["clear"]} clear, {c_v["shared"]} shared ({sum(1 for r in look.values() if r.get("verdict") == "shared" and r.get("professions"))} '
              f'perks from a line a few professions share, tagged with all of them; the rest open to everyone), {c_v["ambiguous"]} ambiguous, '
              f'{c_v["not found"]} not found. Open ones first; a name in amber is where AOGalaxy differs from the readers&#39; guess. '
              'Lines: how many lines mention the name.</p>'
              '<table><tr><th>name</th><th>AOGalaxy</th><th>profession</th><th>readers&#39; guess</th><th>note</th><th>lines</th><th>first mention</th></tr>'
              + ''.join(rows) + '</table>')
# --- by profession ---
P = ['Adventurer', 'Agent', 'Bureaucrat', 'Doctor', 'Enforcer', 'Engineer', 'Fixer', 'Keeper', 'Martial Artist', 'Meta-Physicist',
     'Nano-Technician', 'Shade', 'Soldier', 'Trader']
byp = collections.defaultdict(list)
for i, t in tags.items():
    for p in t['ps']: byp[p].append(i)
secs, toc = [], []
for p in P:
    ids = sorted(byp[p], key=key)
    vs = len({i.split('/')[0] for i in ids})
    toc.append(f'<a href="#{p.replace(" ", "-")}">{esc(p)}</a> {len(ids)}')
    trs = ''.join(f'<tr class="{tags[i]["conf"]}"><td><a href="{UP}v/{esc(lines[i]["version"])}.html">{esc(lines[i]["version"])}</a></td>'
                  f'<td>{text_html(lines[i]["text"])}</td><td class="c">{esc(tags[i]["conf"])}</td><td class="why">{esc(tags[i]["reason"])}'
                  + (f' · also {esc(", ".join(x for x in tags[i]["ps"] if x != p))}' if len(tags[i]['ps']) > 1 else '') + '</td></tr>' for i in ids)
    secs.append(f'<h2 id="{p.replace(" ", "-")}">{esc(p)} <span class="why">{len(ids)} changes in {vs} versions</span></h2><table>{trs}</table>')
# --- the second reading: profession changes, breeds, weapons, and names for the owner to check on Auno ---
def row(i, conf, why, extra=''):
    return (f'<tr class="{esc(conf)}"><td><a href="{UP}v/{esc(lines[i]["version"])}.html">{esc(lines[i]["version"])}</a></td>'
            f'<td>{text_html(lines[i]["text"])}</td>{extra}<td class="c">{esc(conf)}</td><td class="why">{esc(why)}</td></tr>')
def read_tsv(pattern):
    out = []
    for f in sorted(glob.glob(os.path.join(harvest, 'tags', pattern))):
        out += list(csv.DictReader(open(f, encoding='utf-8'), delimiter='	'))
    return out
before = {r['id']: r['professions now'] for r in read_tsv('review_in/part_*.tsv')}
changed = [r for r in read_tsv('results/review_*.tsv') if (r.get('family') or '').strip() == 'professions' and r.get('id') in lines]
second = ''
if changed:
    trs = ''.join(row(r['id'], (r.get('confidence') or '').strip(), r.get('reason') or '',
                      f'<td class="c">{esc((before.get(r["id"]) or "none").replace(";", ", "))} &rarr; {esc((r.get("value") or "none").replace(";", ", "))}</td>')
                  for r in sorted(changed, key=lambda r: key(r['id'])))
    second += f'<h2 id="changed">Professions changed in the second reading <span class="why">{len(changed)} lines</span></h2><table>{trs}</table>'
def fam(fname, col):
    f = os.path.join(harvest, 'tags', fname)
    return list(csv.DictReader(open(f, encoding='utf-8'), delimiter='	')) if os.path.exists(f) else []
br = fam('breeds.tsv', 'breeds')
B = ['Atrox', 'Solitus', 'Nanomage', 'Opifex']
btoc = []
for b in B:
    ids = [r for r in br if b in r['breeds'].split(';')]
    btoc.append(f'<a href="#{b}">{b}</a> {len(ids)}')
    second += f'<h2 id="{b}">{b} <span class="why">{len(ids)} lines</span></h2><table>' + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>'
wp = fam('weapons.tsv', 'tag')
K = ['item', 'family', 'mechanics', 'special attack', 'skill buff', 'weapon perk', 'other']
wtoc = []
for k in K + sorted({r['kind'] for r in wp} - set(K)):
    ids = [r for r in wp if r['kind'] == k]
    if not ids: continue
    wtoc.append(f'<a href="#w-{k.replace(" ", "-")}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="w-{k.replace(" ", "-")}">Weapons: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
pk = fam('perks.tsv', 'tag')
ptoc = []
for k in ['action', 'line', 'system', 'other'] + sorted({r['kind'] for r in pk} - {'action', 'line', 'system', 'other'}):
    ids = [r for r in pk if r['kind'] == k]
    if not ids: continue
    ptoc.append(f'<a href="#p-{k.replace(" ", "-")}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="p-{k.replace(" ", "-")}">Perks: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
sp = fam('specials.tsv', 'tag')
wset = {r['id'] for r in wp}
if sp:
    second += (f'<h2 id="specials">Weapon specials <span class="why">{len(sp)} lines; "also Weapons" where the line talks about a weapon too</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason'] + (' · also Weapons' if r['id'] in wset else '')) for r in sorted(sp, key=lambda r: key(r['id']))) + '</table>')
im = fam('implants.tsv', 'tag')
itoc = []
for k in ['implant', 'symbiant', 'spirit', 'tradeskill', 'other'] + sorted({r['kind'] for r in im} - {'implant', 'symbiant', 'spirit', 'tradeskill', 'other'}):
    ids = [r for r in im if r['kind'] == k]
    if not ids: continue
    itoc.append(f'<a href="#i-{k}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="i-{k}">Implants &amp; symbiants: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
bo = fam('bosses.tsv', 'tag')
botoc = []
for k in ['dyna', 'camp', 'dungeon', 'raid', 'pocket', 'event', 'other'] + sorted({r['kind'] for r in bo} - {'dyna', 'camp', 'dungeon', 'raid', 'pocket', 'event', 'other'}):
    ids = [r for r in bo if r['kind'] == k]
    if not ids: continue
    botoc.append(f'<a href="#b-{k}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="b-{k}">Bosses: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
pe = fam('pets.tsv', 'tag')
petoc = []
for k in ['system', 'pet', 'pet buff', 'charm', 'cosmetic', 'other'] + sorted({r['kind'] for r in pe} - {'system', 'pet', 'pet buff', 'charm', 'cosmetic', 'other'}):
    ids = [r for r in pe if r['kind'] == k]
    if not ids: continue
    petoc.append(f'<a href="#pe-{k.replace(" ", "-")}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="pe-{k.replace(" ", "-")}">Pets: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
tsk = fam('tradeskills.tsv', 'tag')
tstoc = []
for k in ['process', 'skill', 'tools', 'materials', 'implants', 'other'] + sorted({r['kind'] for r in tsk} - {'process', 'skill', 'tools', 'materials', 'implants', 'other'}):
    ids = [r for r in tsk if r['kind'] == k]
    if not ids: continue
    tstoc.append(f'<a href="#ts-{k}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="ts-{k}">Tradeskills: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
me = fam('mechanics.tsv', 'tag')
metoc = []
for k in ['combat', 'speed', 'nanos', 'stats', 'pvp', 'progression', 'other'] + sorted({r['kind'] for r in me} - {'combat', 'speed', 'nanos', 'stats', 'pvp', 'progression', 'other'}):
    ids = [r for r in me if r['kind'] == k]
    if not ids: continue
    metoc.append(f'<a href="#m-{k}">{esc(k)}</a> {len(ids)}')
    second += (f'<h2 id="m-{k}">Game mechanics: {esc(k)} <span class="why">{len(ids)} lines; the reason states the rule</span></h2><table>'
               + ''.join(row(r['id'], r['confidence'], r['reason']) for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
def kinds_section(fname, label, anchor, order, value_col=None):
    # one family's lines grouped by kind; value_col shows the row's value (e.g. which side) in the reason
    rows = fam(fname, 'tag'); toc = []; out = ''
    for k in order + sorted({r['kind'] for r in rows} - set(order)):
        ids = [r for r in rows if r['kind'] == k]
        if not ids: continue
        toc.append(f'<a href="#{anchor}-{k.replace(" ", "-")}">{esc(k)}</a> {len(ids)}')
        out += (f'<h2 id="{anchor}-{k.replace(" ", "-")}">{esc(label)}: {esc(k)} <span class="why">{len(ids)} lines</span></h2><table>'
                + ''.join(row(r['id'], r['confidence'], (f'{r[value_col].replace(";", ", ")} · ' if value_col else '') + r['reason'])
                          for r in sorted(ids, key=lambda r: key(r['id']))) + '</table>')
    return out, (f' · {esc(label)}: ' + ' · '.join(toc) if toc else '')
more_toc = ''
for fname, label, anchor, order, vc in [
        ('pvp.tsv', 'PvP', 'pv', ['notum wars', 'battlestation', 'duel', 'flags', 'balance', 'rewards', 'other'], None),
        ('armor.tsv', 'Armor', 'ar', ['set', 'piece', 'back', 'jewellery', 'utility', 'social', 'rules', 'other'], None),
        ('side.tsv', 'Side', 'sd', ['items', 'places', 'story', 'faction', 'pvp', 'other'], 'sides'),
        ('research.tsv', 'Research', 'rs', ['personal', 'global', 'procs', 'xp', 'other'], None),
        ('utilities.tsv', 'Utilities', 'ut', ['HUD', 'util', 'belt', 'NCU', 'slots', 'other'], None)]:
    o, t = kinds_section(fname, label, anchor, order, vc); second += o; more_toc += t
nf = read_tsv('results/not_found_*.tsv')
if nf:
    second += ('<h2 id="auno">Not in today&#39;s game data <span class="why">for checking on Auno</span></h2><table><tr><th>name</th><th>line</th><th>what the line says</th></tr>'
               + ''.join(f'<tr><td><b>{esc(r.get("name") or "")}</b></td><td>' + (f'<a href="{UP}v/{esc(lines[r["id"]]["version"])}.html">{esc(r["id"])}</a>' if r.get('id') in lines else esc(r.get('id') or ''))
                         + f'</td><td class="why">{esc(r.get("what the line says about it") or "")}</td></tr>' for r in nf) + '</table>')
c = collections.Counter(t['conf'] for t in tags.values())
page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Tags - review</title><link rel="stylesheet" href="{UP}site.css"><style>'
        'table{border-collapse:collapse;width:100%;font-size:.88rem;margin-bottom:1rem}td,th{padding:.3rem .45rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}'
        'tr.unsure td{background:color-mix(in srgb,var(--amber) 14%,transparent)}tr.likely td.c{color:var(--amber)}td.c{font:.75rem var(--mono);white-space:nowrap}'
        'h2{margin-top:2rem}tr.differs td:first-child{color:var(--amber)}.toc a{margin-right:.2rem}</style></head><body><main class="wrap" style="padding-block:1.5rem 3rem">'
        '<h1>Tags: review</h1>'
        f'<p class="why">Local review page. {len(tags)} of {len(lines)} note lines tagged: {c["sure"]} sure, {c["likely"]} likely, '
        f'{c["unsure"]} unsure (shaded). A line under a profession heading counts for that profession.</p>'
        f'<p class="toc"><a href="#names">Names to settle ({len(names)})</a> · ' + ' · '.join(toc) + '</p>'
        + (f'<p class="toc"><a href="#changed">Changed in the second reading ({len(changed)})</a> · Breeds: ' + ' · '.join(btoc)
           + ' · Weapons: ' + ' · '.join(wtoc) + (' · Perks: ' + ' · '.join(ptoc) if ptoc else '') + (f' · <a href="#specials">Weapon specials</a> {len(sp)}' if sp else '') + (' · Implants &amp; symbiants: ' + ' · '.join(itoc) if itoc else '') + (' · Bosses: ' + ' · '.join(botoc) if botoc else '') + (' · Pets: ' + ' · '.join(petoc) if petoc else '') + (' · Tradeskills: ' + ' · '.join(tstoc) if tstoc else '') + (' · Game mechanics: ' + ' · '.join(metoc) if metoc else '') + more_toc + (f' · <a href="#auno">For Auno ({len(nf)})</a>' if nf else '') + '</p>' if changed or br or wp else '')
        + names_html + ''.join(secs) + second + '</main></body></html>')
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write(page)
print('review page:', len(tags), 'tagged lines,', len(names), 'names to settle')
