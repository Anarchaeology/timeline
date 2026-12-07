# A local page for the owner to check every tag the timeline shows (owner, 5 Dec 2026: "inaccurate tags are probably
# worse than missing tags"), item by item as users see them: the notes' lines as the version pages show them (a
# sentence the notes broke over two lines shown joined, a long line shown as parts), with the tags the site gives each
# (SITE/data/tags.json, the filter's own list). The owner removes a wrong tag or adds a missing one, and saves a file
# of the results that is applied back into HARVEST/tags/*.tsv.
#   python -I tag_check.py HARVEST SITE OUT        writes OUT/tag_check.html (review/: kept out of the published docs/)
import sys, os, re, csv, json, html
from html.parser import HTMLParser
harvest, site, out = sys.argv[1:4]
UP = os.path.relpath(site, out).replace(os.sep, '/') + '/'
GROUPS = [('Professions', 'professions.tsv', 'professions'), ('Breeds', 'breeds.tsv', 'breeds'), ('Side', 'side.tsv', 'sides')]
TOPICS = [('weapons', 'Weapons'), ('specials', 'Weapon specials'), ('armor', 'Armor'), ('utilities', 'Utilities'),
          ('implants', 'Implants & symbiants'), ('perks', 'Perks'), ('pets', 'Pets'), ('bosses', 'Bosses'), ('pvp', 'PvP'),
          ('tradeskills', 'Tradeskills'), ('research', 'Research'), ('mechanics', 'Game mechanics'), ('missions', 'Missions')]
# tags proposed for the owner to confirm, not yet on the site (none now: Missions, the generated mission system, was one
# until the owner's tag check gave it to its lines, 7 Dec 2026)
NEW = []
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')            # as build_site.py names the tags
rd = lambda f: list(csv.DictReader(open(os.path.join(harvest, 'tags', f), encoding='utf-8'), delimiter='\t'))
lines = {r['id']: r for r in rd('lines.tsv')}
label, fam_of, conf, why = {}, {}, {}, {}           # slug -> label; label -> its file; (line id, label) -> confidence, reason
groups = {g: [] for g, _, _ in GROUPS}; groups['Topics'] = [lab for _, lab in TOPICS]
for g, f, col in GROUPS:
    for r in rd(f):
        if r['confidence'] == 'unsure': continue
        for x in [x.strip() for x in r[col].split(';') if x.strip()]:
            label[slug(x)] = x; fam_of[x] = f[:-4]; conf[(r['id'], x)] = r['confidence']; why[(r['id'], x)] = r['reason']
            if x not in groups[g]: groups[g].append(x)
for fam, lab in TOPICS:
    label[slug(lab)] = lab; fam_of[lab] = fam
    for r in rd(f'{fam}.tsv'):
        if r['confidence'] == 'unsure': continue
        conf[(r['id'], lab)] = r['confidence']; why[(r['id'], lab)] = r['reason'] + (f' ({r["kind"]})' if r.get('kind') else '')
for fam, lab in NEW:
    if lab not in groups['Topics']: groups['Topics'].append(lab)
    label[slug(lab)] = lab; fam_of[lab] = fam
SUG = {}                                 # line id -> [(tag label, reason)], from HARVEST/tags/suggest_<tag>.tsv
for fam, lab in TOPICS + NEW:
    sp = os.path.join(harvest, 'tags', f'suggest_{fam}.tsv')
    if os.path.exists(sp):
        for r in csv.DictReader(open(sp, encoding='utf-8'), delimiter='\t'): SUG.setdefault(r['id'], []).append((lab, r.get('reason', '')))
groups['Professions'].sort(); groups['Breeds'].sort()
groups['Side'].sort(key=lambda s: ['Omni', 'Clan', 'Neutral'].index(s) if s in ('Omni', 'Clan', 'Neutral') else 9)
class Items(HTMLParser):
    """Each element of a version page's notes that carries a line id (data-l), with its own text (not its sub-items')."""
    def __init__(self):
        super().__init__(); self.stack, self.items, self.on = [], [], False
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'div' and a.get('id') == 'notes': self.on = True
        if not self.on: return
        if 'data-l' in a:
            self.items.append(dict(el=a['data-l'], also=(a.get('data-also') or '').split(), text=[])); self.stack.append((tag, len(self.items) - 1))
        else: self.stack.append((tag, None))
    def handle_endtag(self, tag):
        if not self.on: return
        while self.stack:
            t, _ = self.stack.pop()
            if t == tag: break
        if tag == 'div' and not any(t == 'div' for t, _ in self.stack) and not self.stack: self.on = False
    def handle_data(self, d):
        if not self.on: return
        for _, i in reversed(self.stack):
            if i is not None: self.items[i]['text'].append(d); break
TAGS = json.load(open(os.path.join(site, 'data', 'tags.json'), encoding='utf-8'))['lines']
vkey = lambda v: [int(x) for x in v.split('.')]
rows = []
# every line the version pages show, tagged or not (owner, 5 Dec 2026: "i might as well just do every single line"),
# plus the few tagged lines a page doesn't show
VERS = sorted({f[:-5] for f in os.listdir(os.path.join(site, 'v')) if f.endswith('.html')} | set(TAGS), key=vkey)
for v in VERS:
    p = Items(); p.feed(open(os.path.join(site, 'v', f'{v}.html'), encoding='utf-8').read())
    items = [dict(i, text=re.sub(r'\s+', ' ', ''.join(i['text'])).strip()) for i in p.items]
    pos = {i['el']: n for n, i in enumerate(items)}
    joined = {a for i in items for a in i['also']}     # lines shown joined into the one before (code review of #9)
    def order(el): return (pos.get(el, 10 ** 6), [float(x) for x in el.split('/')])
    for el in sorted(set(TAGS.get(v, {})) | set(pos), key=order):
        n = pos.get(el)
        if n is None and el.split('.')[0] in joined: continue
        if n is not None and not items[n]['text']: continue
        base = el.split('.')[0]; srcs = [f'{v}/{base}'] + ([f'{v}/{a}' for a in items[n]['also']] if n is not None else [])
        labs = [label[k] for k in TAGS.get(v, {}).get(el, []) if k in label]
        def pick(d, t): return next((d[(s, t)] for s in srcs if (s, t) in d), '')
        line = lines.get(f'{v}/{base}', {})
        text = items[n]['text'] if n is not None else re.sub(r'\*\*', '', line.get('text', ''))
        rows.append(dict(id=f'{v}/{el}', v=v, sl=el, h=line.get('set heading', ''), t=text,
                         hidden=n is None, joined=items[n]['also'] if n is not None else [],
                         p=items[n - 1]['text'] if n else '', n=items[n + 1]['text'] if n is not None and n + 1 < len(items) else '',
                         tags={t: pick(conf, t) or 'sure' for t in labs}, why={t: pick(why, t) for t in labs},
                         sug=list({t: [t, w] for s in srcs for t, w in SUG.get(s, []) if t not in labs}.values())))
data = dict(rows=rows, groups=[[g, groups[g]] for g in ('Professions', 'Breeds', 'Side', 'Topics')], fam=fam_of, up=UP)
os.makedirs(out, exist_ok=True)
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tag_check.html'), encoding='utf-8').read()
page = page.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
open(os.path.join(out, 'tag_check.html'), 'w', encoding='utf-8', newline='\n').write(page)
print('tag check page:', len(rows), 'items,', sum(1 for r in rows if r['sug']), 'with a suggestion,', sum(1 for r in rows if r['tags']), 'tagged,', sum(len(r['tags']) for r in rows), 'tags,', sum(r['hidden'] for r in rows),
      'not shown on their page ->', os.path.join(out, 'tag_check.html'))
