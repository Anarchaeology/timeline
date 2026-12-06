# A local page for the owner to decide the notes cleanup's open questions (owner, 5 Dec 2026): the plain lines among
# bullets (a change, a paragraph, or a heading the source lost?), stars that may be characters, and the major typos the
# proofreading found, each shown in its place with the lines around it and a suggested answer.
#   python -I clean_review.py HARVEST OUT        writes OUT/clean_review.html (review/: kept out of the published docs/)
# Reads HARVEST/notes/clean/review.tsv and typos_proposed.tsv; the page saves a decisions file that
# tools/clean_apply.py applies to the cleaned notes and clean/corrections.tsv.
import sys, os, re, csv, json, html
harvest, out = sys.argv[1:3]
cd = os.path.join(harvest, 'notes', 'clean')
def rows(f):
    p = os.path.join(cd, f)
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)) if os.path.exists(p) else []
def lines_of(v):
    out_ = []
    for l in open(os.path.join(cd, f'{v}.md'), encoding='utf-8'):
        m = re.match(r'^(\S+)\s+(h|p|x|-+)\s+(.*)$', l.rstrip('\n'))
        if m and re.match(r'\d+/', m.group(1)): out_.append((m.group(1).split('+')[0], m.group(2), m.group(3)))
    return out_
cache = {}
def context(v, lid):
    if v not in cache: cache[v] = lines_of(v)
    ls = cache[v]
    k = next((i for i, x in enumerate(ls) if x[0] == lid), None)
    if k is None: return [], None
    return [dict(id=x[0], kind=x[1], text=x[2], me=i == k) for i, x in enumerate(ls) if abs(i - k) <= 2 and x[1] != 'x'], ls[k]
items = []
for r in rows('review.tsv'):
    if r.get('decision'): continue
    ctx, me = context(r['version'], r['line'])
    items.append(dict(key=f"{r['kind']}|{r['version']}|{r['line']}", type=r['kind'], v=r['version'], line=r['line'],
                      q=r['question'], sug=r['suggestion'], text=r['text'], ctx=ctx))
for r in rows('typos_proposed.tsv'):
    if r.get('decision'): continue
    ctx, me = context(r['version'], r['line'])
    ok = bool(me) and r['before'] in me[2]
    items.append(dict(key=f"typo|{r['version']}|{r['line']}|{r['before']}", type='typo', v=r['version'], line=r['line'],
                      q=r.get('reason', ''), before=r['before'], after=r['after'], sug='accept' if ok else 'reject',
                      missing=not ok, ctx=ctx))
vk = lambda v: [int(x) for x in v.split('.')]
items.sort(key=lambda i: (vk(i['v']), [float(x) for x in i['line'].split('/')]))
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clean_review.html'), encoding='utf-8').read()
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'clean_review.html'), 'w', encoding='utf-8', newline='\n').write(
    page.replace('/*DATA*/null', json.dumps(dict(items=items), ensure_ascii=False).replace('</', '<\\/')))
print('clean review page:', len(items), 'items:', {t: sum(1 for i in items if i['type'] == t) for t in ('line', 'stars', 'typo')})
