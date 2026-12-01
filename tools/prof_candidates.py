# Profession threads for the timeline forum's profession boards (owner, 30 Nov 2026): threads the patch-centred sort
# (taste_sort.py) already found but cut, read again with a looser bar, to give each profession's board more of its
# players' own talk. No new search: the patch-centred set is the backbone, this only lets more of it through.
#   python -I prof_candidates.py HARVEST FORUM_THREADS OUTDIR
# Reads HARVEST/taste_sort.tsv (bins and reasons), the presort lists (boards, pages, slugs), the owner's marks, and each
# thread's opening post (the 2001-03 forum dump, the saved 2004+ pages, the saved forums.funcom.com topics). Writes
# OUTDIR/prof_presort_<source>.tsv in the presort format review_page.py reads, one row per cut thread that is about a
# profession, with a suggested mark:
#   keep  real discussion (3+ people, 5+ posts), whatever its kind: wishlists, complaints, "how is the MA now" threads
#         are the colour the boards want; the owner's earlier drops under the strict bar are suggested again, noted
#   drop  one person, or a kind that is never wanted: trolls, April Fools, logistics, downtime, tech support, database
#         updates, procedural threads, German copies, error pages
import sys, os, re, csv, json, gzip, html, collections
harvest, forum_threads, outdir = sys.argv[1:4]

import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from aoprof import PROF, PROF_RE, professions

def plain(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()

# --- the opening post of each thread ---
first_post = {}
for line in gzip.open(forum_threads, 'rt', encoding='utf-8'):
    t = json.loads(line)
    if t.get('posts'): first_post[('legacy', t['key'])] = plain(t['posts'][0].get('h', ''))[:4000]
for sub in ('forum', 'forum_retry'):
    done = os.path.join(harvest, sub, 'done.tsv')
    if not os.path.exists(done): continue
    for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
        m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if not m or re.search(r'/page\d+$', r[1]) or ('later', m.group(1)) in first_post: continue
        s = open(os.path.join(harvest, sub, 'files', r[8]), encoding='utf-8', errors='replace').read()
        b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', s, re.S)
        first_post[('later', m.group(1))] = plain(b.group(1))[:4000] if b else ''
for d in ('funcomforum', 'announcements'):
    for f in os.listdir(os.path.join(harvest, d, 'topics')) if os.path.isdir(os.path.join(harvest, d, 'topics')) else []:
        try: j = json.load(open(os.path.join(harvest, d, 'topics', f), encoding='utf-8'))
        except Exception: continue
        posts = (j.get('post_stream') or {}).get('posts') or []
        if posts: first_post.setdefault(('funcom', f[:-5]), plain(posts[0].get('cooked', ''))[:4000])

# --- presort rows (board, pages, slug) and the owner's marks ---
presort = {}
for src, f in (('legacy', 'legacy_presort.tsv'), ('later', 'later_presort.tsv'), ('funcom', 'funcom_presort.tsv')):
    for l in open(os.path.join(harvest, f), encoding='utf-8'):
        if l.startswith('#'): continue
        r = l.rstrip('\n').split('\t')
        presort[(src, r[0])] = r
SRC = {'2001-03 archive': 'legacy', '2004+ download': 'later', '2018+ forums.funcom.com': 'funcom'}
marks = {}
for f in sorted(os.listdir(harvest)):
    if re.match(r'(calibration|survivors)_marks_\d+\.tsv$', f):
        for r in csv.DictReader(open(os.path.join(harvest, f), encoding='utf-8'), delimiter='\t'):
            if r.get('source') in SRC: marks[(SRC[r['source']], r['id'])] = (r['mark'], r.get('reason') or '')

NEVER = re.compile(r'troll|april|logistics|downtime|maintenance notice|tech support|bug reports|editor news|database|'
                   r'procedural|german copy|error page|patcher|no other copy saved|speculation', re.I)
out = collections.defaultdict(list)
counts = collections.Counter()
for r in csv.DictReader(open(os.path.join(harvest, 'taste_sort.tsv'), encoding='utf-8'), delimiter='\t'):
    if r['bin'] != 'cut': continue
    src, tid = r['source'], r['id']
    pr = presort.get((src, tid))
    if not pr: continue
    profs = professions(r['title'], r['board'], first_post.get((src, tid), ''))
    if not profs: continue
    people, posts = int(r['people'] or 0), int(r['posts'] or 0)
    owner = marks.get((src, tid))
    why = [', '.join(profs), f'{people} people, {posts} posts', 'cut for: ' + r['reasons']]
    if owner and owner[0] == 'drop': why.append('you marked it drop under the strict bar' + (f' ("{owner[1]}")' if owner[1] else ''))
    if NEVER.search(r['reasons']): sug = 'drop'
    elif people >= 3 and posts >= 5: sug = 'keep'
    else: sug = 'drop'
    counts[(profs[0], sug)] += 1
    row = [tid, sug, str(posts), '; '.join(why), pr[4], pr[5], pr[6], f'[{profs[0]}] ' + pr[7]] + pr[8:9]
    out[src].append(row)
for src, rows in out.items():
    rows.sort(key=lambda x: (x[7], x[5]))
    with open(os.path.join(outdir, f'prof_presort_{src}.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# id\tsuggestion\tscore\treasons\tboard\tstarted\tpages\ttitle\n')
        for row in rows: f.write('\t'.join(row) + '\n')
print('candidates:', sum(len(v) for v in out.values()), {k: len(v) for k, v in out.items()})
for p in PROF: print(f'{p:16} keep {counts[(p, "keep")]:3}  drop {counts[(p, "drop")]:3}')
