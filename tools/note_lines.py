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
with open(os.path.join(out, 'lines.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
    fh.write('id\tversion\tset heading\ttext\tcandidate\n')
    for r in rows: fh.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
import collections
print(len(rows), 'lines;', dict(collections.Counter(r[4] or 'not a candidate' for r in rows)))
