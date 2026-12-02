# Every line of the patch notes with a stable id, for tagging (owner, 1 Dec 2026: tags per change, not per version).
#   python -I note_lines.py HARVEST
# Reads HARVEST/notes/versions/<version>.json; writes HARVEST/tags/lines.tsv: id, version, set heading, text, and a first
# "candidate" net for the profession tags (wide on purpose: a line naming a profession, one of the classic
# abbreviations, or the kind of thing that belongs to one profession - a nano, perk, special attack, research line, pet,
# or a profession-only item family). The net decides only what gets read closely; the reading decides the tags.
# id = <version>/<set number>/<line number within the set's text>, counting from 1, blank lines included, so an id
# keeps pointing at the same line while the notes don't change.
import sys, os, re, json, csv
harvest = sys.argv[1]
d = os.path.join(harvest, 'notes', 'versions')
out = os.path.join(harvest, 'tags'); os.makedirs(out, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aoprof import PROF

PROF_WORDS = re.compile('|'.join(f'(?:{p})' for p in PROF.values()) + r'|\bcrats?\b|\bdocs?\b|\bengi\w*\b|\benfo?s?\b|\bnt\b|\bma\b|\bmp\b|'
                        r'\badvy\b|\bsolj\w*|\bsol\b|\bkeeps?\b|\bshades?\b|\bfix\b', re.I)
NET = re.compile(r'nano|perk|special attack|\bspecials?\b|research|\bpets?\b|\bbots?\b|\bcalms?\b|\broots?\b|\bsnares?\b|\bheals?\b|'
                 r'\bnukes?\b|debuff|\bbuffs?\b|\bauras?\b|\bprocs?\b|wrangl|\bdimach|sneak attack|backstab|fling shot|burst|full auto|'
                 r'aimed shot|brawl|fast attack|riposte|\bblitz|\bstun|\bcharm|\bmezz?|\bblind|\binit|\bevade|\bdodge|duck-?exp|'
                 r'\btaunt|\bmochams?|composite|\bkirch|grid armou?r|\bsummon|\bdrain|\bhot\b|\bdot\b|deflect|\breflect|'
                 r'\bshield|\bteleport|\bhack|\btrimmers?|\bcocoon|\bdivest|\bribbon|\bstance|\brage\b|\bfury|\bcrit|'
                 r'battle ?suit|\bmartial|\bdimension|\bxan\b|\bsurgery|treatment|first aid|psychology|matter|bio met|time and space|'
                 r'sensory|psycho mod|\bnano ?(skill|pool|cost|init|program|formula|resist)', re.I)
rows = []
for f in sorted(os.listdir(d)):
    if not f.endswith('.json'): continue
    v = f[:-5]
    j = json.load(open(os.path.join(d, f), encoding='utf-8'))
    for si, n in enumerate(j['notes'], 1):
        for li, l in enumerate(n['text'].split('\n'), 1):
            t = l.strip()
            if not t or len(re.sub(r'\W', '', t)) < 3: continue
            cand = 'prof' if PROF_WORDS.search(t) else ('net' if NET.search(t) else '')
            rows.append([f'{v}/{si}/{li}', v, n['heading'] or '', t, cand])
# Tags follow the text, not the place (code review, 1 Dec 2026: ids are places, and a change to a version's notes, like
# 18.7's restored "Weapon Changes", would quietly move its tags onto other lines). HARVEST/tags/line_ids.tsv (kept in
# git) holds each id with a fingerprint of its text as it was when last numbered. Where a version's lines changed, every
# reading in HARVEST/tags/results/*.tsv moves to the id that now holds the same text; a reading whose line is gone, or
# whose text is now on more than one line it can't tell apart, is reported and marked "gone:<old id>" so it tags nothing.
import hashlib, difflib, collections
def key(t): return hashlib.sha1(re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip().encode()).hexdigest()[:12]
_ids = os.path.join(out, 'line_ids.tsv')
new_keys = {r[0]: key(r[3]) for r in rows}
if os.path.exists(_ids):
    old_keys = dict(l.rstrip('\n').split('\t') for l in list(open(_ids, encoding='utf-8'))[1:] if l.strip())
    def by_v(k):
        g = collections.defaultdict(list)
        for i in k: g[i.rsplit('/', 2)[0]].append(i)
        return g
    ov, nv = by_v(old_keys), by_v(new_keys)
    move, gone = {}, []
    for v in sorted(set(ov) | set(nv)):
        a, b = ov.get(v, []), nv.get(v, [])
        if [old_keys[i] for i in a] == [new_keys[i] for i in b] and a == b: continue
        ka, kb = [old_keys[i] for i in a], [new_keys[i] for i in b]
        m = {}
        for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ka, kb, autojunk=False).get_opcodes():
            if t == 'equal':
                for d in range(i2 - i1): m[a[i1 + d]] = b[j1 + d]
        left = [i for i in a if i not in m]
        for i in left:                      # moved elsewhere in the version: only if its text is on one free line
            c = [j for j in b if new_keys[j] == old_keys[i] and j not in m.values()]
            if len(c) == 1: m[i] = c[0]
            else: gone.append(i)
        for i, j in m.items():
            if i != j: move[i] = j
    if move or gone:
        changed = 0
        for f in sorted(os.listdir(os.path.join(out, 'results'))):
            if not f.endswith('.tsv'): continue
            fp = os.path.join(out, 'results', f)
            ls = open(fp, encoding='utf-8').read().split('\n')
            n = 0
            for k, l in enumerate(ls[1:], 1):
                i, sep, rest = l.partition('\t')
                if i in move: ls[k] = move[i] + sep + rest; n += 1
                elif i in gone: ls[k] = 'gone:' + i + sep + rest; n += 1
            if n: open(fp, 'w', encoding='utf-8', newline='\n').write('\n'.join(ls)); changed += n
        print(f'tag readings moved with their text: {changed} rows; ids moved {len(move)}, lines gone {len(gone)}')
        for i in gone: print('  line gone, its readings marked gone:', i)
with open(_ids, 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('id\ttext fingerprint\n')
    for r in rows: fh.write(f'{r[0]}\t{new_keys[r[0]]}\n')
with open(os.path.join(out, 'lines.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('id\tversion\tset heading\ttext\tcandidate\n')
    for r in rows: fh.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
import collections
print(len(rows), 'lines;', dict(collections.Counter(r[4] or 'not a candidate' for r in rows)))
