# Picks a calibration sample of presorted patch threads for the owner to mark, so the sort can learn their taste
# before cutting the rest unseen.
#   python -I calibration_sample.py OUT.tsv N SOURCE=PRESORT.tsv [SOURCE=PRESORT.tsv ...]
# Draws about N threads spread over four eras (2001-03, 2004-08, 2009-17, 2018 on) and, within each, weighted to the
# borderline: low-scoring keeps (score 3-4), unsures and near drops (score -1 to 0) make up most of it, with a few
# confident keeps (5+) and confident drops (-2 or lower) to check those ends. Fixed seed, so the sample can be redrawn.
# OUT.tsv: source, id (as in the presort), stratum, then the presort's columns.
import sys, random, collections

out, n = sys.argv[1], int(sys.argv[2])
rows = []
for a in sys.argv[3:]:
    src, path = a.split('=', 1)
    for l in open(path, encoding='utf-8'):
        if l.startswith('#'): continue
        r = l.rstrip('\n').split('\t')
        rows.append((src, r))

def era(d):
    y = int(d[:4]) if d[:4].isdigit() else 0
    return '2001-03' if y <= 2003 else '2004-08' if y <= 2008 else '2009-17' if y <= 2017 else '2018+'

def band(r):
    s = int(r[2])
    if r[1] == 'keep': return 'keep, sure' if s >= 5 else 'keep, borderline'
    if r[1] == 'drop': return 'drop, sure' if s <= -2 else 'drop, borderline'
    return 'unsure'

SHARE = {'keep, borderline': 0.28, 'unsure': 0.30, 'drop, borderline': 0.20, 'keep, sure': 0.11, 'drop, sure': 0.11}
groups = collections.defaultdict(list)
for src, r in rows: groups[(era(r[5]), band(r))].append((src, r))
eras = sorted({k[0] for k in groups})
rng = random.Random(2026)
picked = []
for e in eras:
    for b, share in SHARE.items():
        pool = groups.get((e, b), [])
        k = min(len(pool), max(1, round(n / len(eras) * share))) if pool else 0
        picked += [(src, r, f'{e} / {b}') for src, r in rng.sample(pool, k)]
rng.shuffle(picked)
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('# source\tid\tstratum\tsuggestion\tscore\treasons\tboard\tstarted\tpages\ttitle\n')
    for src, r, st in picked: f.write('\t'.join([src, r[0], st] + r[1:8]) + '\n')
print(len(picked), 'threads;', dict(collections.Counter(st.split(' / ')[0] for _, _, st in picked)),
      dict(collections.Counter(st.split(' / ')[1] for _, _, st in picked)))
