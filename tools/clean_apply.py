# The owner's decisions on the notes cleanup (a file saved from review/clean_review.html), applied to the cleaned notes.
#   python -I clean_apply.py HARVEST DECISIONS.tsv
# A plain line's kind (bullet, paragraph, heading) and a line's stars (characters or bold) change in its
# clean/<version>.md; an accepted typo is fixed there and listed in clean/corrections.tsv, which build_site.py checks
# the cleaned words against; every decision is written back to clean/review.tsv or clean/typos_proposed.tsv, so the page
# doesn't ask again.
import sys, os, re, csv, collections
harvest, dec_path = sys.argv[1:3]
cd = os.path.join(harvest, 'notes', 'clean')
decisions = list(csv.DictReader(open(dec_path, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
by_v = collections.defaultdict(list)
for d in decisions: by_v[d['version']].append(d)
LINE = re.compile(r'^(\S+)(\s+)(h|p|x|-+)(\s+)(.*)$')
corr_rows, n = [], collections.Counter()
for v, ds in by_v.items():
    p = os.path.join(cd, f'{v}.md'); ls = open(p, encoding='utf-8').read().split('\n')
    for d in ds:
        k = next((i for i, l in enumerate(ls) if (m := LINE.match(l)) and m.group(1).split('+')[0] == d['line']), None)
        if k is None: print('no such line, skipped:', v, d['line']); n['skipped'] += 1; continue
        m = LINE.match(ls[k]); ids, kind, text = m.group(1), m.group(3), m.group(5)
        if d['type'] == 'line' and d['decision'] in ('-', 'p', 'h'):
            if d['decision'] == 'h': text = text.rstrip(':').rstrip()
            kind = d['decision']; n['line'] += 1
        elif d['type'] == 'stars':
            if d['decision'] == 'bold': text = text.replace('\\*\\*', '**')
            n['stars'] += 1
        elif d['type'] == 'typo':
            if d['decision'] == 'accept':
                if d['before'] not in text: print('typo text not found, skipped:', v, d['line'], d['before']); n['skipped'] += 1; continue
                text = text.replace(d['before'], d['after'], 1); n['typo fixed'] += 1
                corr_rows.append([v, d['line'], d['before'], d['after'], 'typo', 'accepted'])
            else: n['typo left'] += 1
        ls[k] = f'{ids:<10} {kind:<4} {text}'
    open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(ls))
# the corrections the build checks the cleaned words against
cp = os.path.join(cd, 'corrections.tsv')
have = [l.rstrip('\n').split('\t') for l in open(cp, encoding='utf-8')][1:] if os.path.exists(cp) else []
seen = {tuple(r[:3]) for r in have}
with open(cp, 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tline\tbefore\tafter\tkind\tdecision\n')
    for r in have + [r for r in corr_rows if tuple(r[:3]) not in seen]: f.write('\t'.join(r) + '\n')
# the questions answered, so the page doesn't ask them again
def mark(fname, keyf):
    p = os.path.join(cd, fname)
    if not os.path.exists(p): return
    rows = list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)); cols = list(rows[0]) if rows else []
    got = {keyf(d): d['decision'] for d in decisions}
    for r in rows:
        k = keyf(r)
        if k in got: r['decision'] = {'accept': 'accepted', 'reject': 'rejected'}.get(got[k], got[k])
    if 'decision' not in cols: cols.append('decision')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows: f.write('\t'.join(r.get(c, '') or '' for c in cols) + '\n')
mark('review.tsv', lambda r: (r.get('kind') or r.get('type'), r['version'], r['line']))
mark('typos_proposed.tsv', lambda r: ('typo', r['version'], r['line'], r['before']))
print('applied:', dict(n))
