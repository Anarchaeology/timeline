# The notes cleaned for reading (owner, 5 Dec 2026: "the minimum amount of changes" for a polished read): one file per
# version, HARVEST/notes/clean/<version>.md, that the pages, the timeline and patch-notes.csv show as it is.
#   python -I clean_notes.py HARVEST [versions...]            write the files of versions that have none yet
#   python -I clean_notes.py HARVEST --force [versions...]    write them again: the owner's decisions and accepted
#                                                            corrections are kept, other hand edits are lost
#
# The rules, applied here once, then kept and edited by hand:
#   - headings bold, with no colon; a title or first line that only restates the version or its date is not shown
#     (a later update's label stays: it tells the updates apart)
#   - a capital letter at the start of every line
#   - in a list of changes, every change a bullet: a set with no list marks at all becomes bullets; a plain line in a
#     set that has some is listed in clean/review.tsv for the owner (a change, or a paragraph of explanation?)
#   - bold inside a line as **bold**, whether the source used two stars or the launcher's one; the launcher's
#     "words":link as [words](link); a star that is a character, \*
#   - a sentence the source broke over two lines is one line, on the first line's id ("1/12+1/13"); items run
#     together on one line are lines of their own ("1/29.2"), as the pages have shown them since 3 Dec 2026
#   - words are Funcom's: only major typos change, each one in clean/corrections.tsv (build_site.py checks)
#
# A file, per set of notes ("## 1", "## 2" ...), says whether its title shows, then one line per line of the notes:
#   1/2     -    Optimized resource management to reduce amount of loading.     a bullet ("--" one level in, "---" two)
#   1/1     h    General Changes                                                 a heading
#   1/9     p    The GUI introduced a year ago has gotten another upgrade...     a paragraph
#   1/4     x    Patch date: Nov 27th 2013                                       not shown (its words kept for the check)
import sys, os, re, json
harvest = sys.argv[1]
args = [a for a in sys.argv[2:] if not a.startswith('--')]
force = '--force' in sys.argv
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'plain_pages.py'), encoding='utf-8').read()
ns = {'re': re}
for name in ('MARK', 'RUN', 'REPEATS', '_MON', '_DAY', '_FILL'):
    exec(re.search(rf'^{name} = .*$', src, re.M).group(0), ns)
for fn in ('def tidy(text):',):
    i = src.index(fn); j = src.index('\ndef ', i + 5); exec(src[i:j], ns)
tidy, MARK, REPEATS = ns['tidy'], ns['MARK'], ns['REPEATS']
_i = src.index('PREAMBLE_ALSO = {'); _j = src.index('}', _i) + 1
PREAMBLE_ALSO = eval(re.sub(r'#.*', '', src[_i + len('PREAMBLE_ALSO = '):_j]))      # (version, text) openers to hide
STAR = re.compile(r'(?<![*\w])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![*\w])')
LINK = re.compile(r'"([^"]+)":((?:https?:)\S+?)(?=[.,;)]?(?:\s|$))')
DEADLINK = re.compile(r'"([^"]+)":(?:email:|/)\S+?(?=[.,;)]?(?:\s|$))')      # a relative or e-mail link: its words only

def redundant(t, v=None):
    """only a version number, a date and filler words ("18.4.6 Update Release Notes", "Changes from 12.5-12.6"); with v,
    it must name a number or date (a heading of filler words alone, "Changes", is a real heading: code review of #12),
    and every version it names must be v or one it steps from ("from 12.5-12.6")"""
    if v is not None:
        if not re.search(r'\d', t): return False
        # the versions it names, as Funcom wrote them ("v14.2.1", "15.4.0" for 15.4, "17.05" for 17.0.5), compared by
        # their digits less trailing zeros; a date ("17.04.02", two digits each) is not one
        digits = lambda x: re.sub(r'\D', '', x).rstrip('0')
        named = [n for n in re.findall(r'(?<![\d.])(\d{2}\.\d+(?:\.\d+)*)', t)
                 if not re.fullmatch(r'\d\d\.\d\d\.\d\d', n) and 11 <= int(n.split('.')[0]) <= 19]
        if named and digits(v) not in {digits(n) for n in named} and not re.search(r'\bfrom\b|-|\bto\b', t.lower()): return False
    t = re.sub(r'[*_]', '', t.lower())
    t = re.sub(r'\bv?\d+(\.\d+)*(st|nd|rd|th)?\b', ' ', t)
    t = re.sub(rf'\b({ns["_MON"]}|{ns["_DAY"]}|{ns["_FILL"]}|notes|patch|preliminary|live|server|servers|only|test)\b', ' ', t)
    return not re.search(r'[a-z]', t)
def heading(w):
    """a line that is a heading: wholly bold (two stars, or one where it reads as a heading), short, not a sentence"""
    w = w.strip()
    if w.count('**') == 1 and (w.startswith('**') or w.endswith('**')): w = f"**{w.strip('*')}**"
    m = re.fullmatch(r'\*\*([^*]+?)\*\*:?|\*([A-Za-z][^*]{0,58}[^*.!?])\*:?', w)
    if not m: return None
    h = (m.group(1) or m.group(2)).strip()
    return h if len(h) <= 70 and not re.search(r'[!?]$', h) and not (h.endswith('.') and len(h) > 40) else None
def cap(t):
    """a capital at the start of the line; not a command ("/org"), an address or an abbreviation"""
    m = re.match(r'([\W_]*)([a-z])', t)
    if not m or t.lstrip('*"\'(').startswith(('/', 'e.g', 'i.e', 'vs.', 'www.', 'ctrl', 'http')): return t
    return t[:m.start(2)] + m.group(2).upper() + t[m.end(2):]
def titlelike(t):
    """a plain line that reads as a heading: a few words, no sentence end ("Items", "Nano Changes", "New starting area")"""
    s = t.rstrip(':').strip(); ws = s.split()
    if s.startswith('/') or re.match(r'^\d+[.)] ', s) or any(not re.search(r'[A-Za-z]', w) for w in ws): return False
    if re.match(r'^(fixed|added|removed|changed|corrected|increased|decreased|reduced|lowered|raised|improved|updated|adjusted|made)\b', s, re.I): return False
    return (0 < len(ws) <= 5 and not re.search(r'[.!?;,]$', s)
            and (len(ws) <= 3 or sum(1 for w in ws if not w[:1].isalpha() or w[:1].isupper()) >= len(ws) - 1))
def inline(t, literal=False):
    if literal: t = t.replace('**', '\x00')                                       # stars the game showed: characters
    elif t.count('**') % 2: t = t.replace('**', '')                               # a stray, unpaired: dropped
    t = STAR.sub(r'**\1**', t)
    # bold run into the word after or before it ("**Ayria**added", 18.3.1): a space the scrape lost, outside the pair
    # only (code review of #12: "**Note**: this is **important**" kept its spaces where they were)
    def spaced(m):
        a, b = m.start(), m.end()
        return (' ' if a and re.match(r'[A-Za-z0-9,.;:]', t[a - 1]) else '') + m.group(0) + (' ' if b < len(t) and re.match(r'[A-Za-z0-9(]', t[b]) else '')
    t = re.sub(r'\*\*[^*\s](?:[^*]*?[^*\s])?\*\*', spaced, t)
    t = t.replace('\x00', '\\*\\*')
    t = LINK.sub(lambda m: f'[{m.group(1)}]({m.group(2)})', t)
    t = DEADLINK.sub(r'\1', t)
    return re.sub(r'\s+', ' ', t).strip()
CHANGE = re.compile(r'^(fixed|added|removed|changed|corrected|increased|decreased|reduced|lowered|raised|improved|updated|'
                    r'adjusted|made|new|the|a|an|it|you|players?|characters?|monsters?|npcs?|all|some|several|now)\b', re.I)

def clean(v, j):
    """the cleaned file's text for version v, and its open questions for the owner"""
    out, review = [f'# {v}', ''], []
    rep = REPEATS.get(v)
    for si, n in enumerate(j['notes'], 1):
        later = n['filed'].startswith('dated update')
        title = (n['heading'] or '').strip()
        if not title: out.append(f'## {si}  no title')
        elif later or not (redundant(title, v) or (v, title) in PREAMBLE_ALSO): out.append(f'## {si}  title shown: {title}')
        else: out.append(f'## {si}  title not shown: {title}')
        raw = n['text'].split('\n')
        rows = [r for r in tidy(n['text']) if r[3].strip()]
        has_items = any(r[2] for r in rows)
        # where a repeat of another version's notes starts (17.5.1, 18.3.1): its lines are not shown
        rep_from = None
        if rep and si == 1:
            own = [k for k, l in enumerate(raw) if l.strip()]
            rep_from = own[rep[0]] if len(own) > rep[0] else None
        lead = True
        for ln, ind, item, words, part, also, took in rows:
            lid = f'{si}/{ln + 1}' + (f'.{part}' if part > 1 else '') + ''.join(f'+{si}/{x + 1}' for x in also)
            w = words.strip()
            if rep_from is not None and ln >= rep_from:
                out.append(f'{lid:<10} x    {w}'); continue
            h = None if item else heading(w)
            if lead and not item and (redundant(w, v) or (h and redundant(h, v)) or (v, w) in PREAMBLE_ALSO) and not later:
                out.append(f'{lid:<10} x    {w}'); continue                      # a first line restating the version
            lead = False
            if h is not None:
                out.append(f'{lid:<10} h    {cap(inline(h.rstrip(":").rstrip()))}'); continue
            # a heading run into its first item ("**Daily Mission changes:**- Wider level ranges...", 18.4.8): both
            m = re.match(r'^\*\*([^*]{1,60}?):?\*\*:?\s*-\s*(\S.*)$', w)
            if m and not item:
                out.append(f'{lid:<10} h    {cap(inline(m.group(1).rstrip(":")))}')
                out.append(f'{lid.split("+")[0] + ".2":<10} -    {cap(inline(m.group(2)))}'); continue
            literal = w.count('**') % 2 == 1 and not (w.startswith('**') or w.endswith('**'))
            if literal: review.append((v, lid.split('+')[0], 'stars', 'The stars in this line look like characters (shown as stars), not bold. Right?', 'characters', w))
            t = w
            if not literal and t.count('**') % 2 and t.startswith('**'): t = t[2:]      # a stray opening pair (11.3)
            while (m := MARK.match(t)) and not item: t = t[m.end():].lstrip(); item = True    # a mark inside the stars
            t = cap(inline(t, literal))
            if item: out.append(f'{lid:<10} {"-" * (ind + 1):<4} {t}')
            elif not has_items: out.append(f'{lid:<10} -    {t}')
            else:
                nxt = next((r for r in rows if r[0] > ln), None)
                # a heading the source lost its bold for: settled without asking when it plainly reads as one
                if re.match(r'^\d+[.)] ', t): out.append(f'{lid:<10} p    {t}'); continue     # a numbered step: as it is
                if nxt and (titlelike(t) or (t.endswith(':') and len(t) <= 60 and nxt[2] and not t.startswith('/'))):
                    out.append(f'{lid:<10} h    {t.rstrip(":").rstrip()}'); continue
                short = len(t) <= 50 and not re.search(r'[.!?:;,]$', t)
                if short and nxt and nxt[2]: sug, q = 'h', 'A short plain line before a list: a heading the source lost?'
                elif CHANGE.match(t) and len(t) < 300: sug, q = '-', 'A plain line among bullets: a change (bullet) or a paragraph?'
                else: sug, q = 'p', 'A plain line among bullets: a paragraph of explanation, or a change (bullet)?'
                review.append((v, lid.split('+')[0], 'line', q, sug, t))
                out.append(f'{lid:<10} {sug if sug != "-" else "-":<4} {t}' if sug != 'h' else f'{lid:<10} h    {t}')
        out.append('')
    return '\n'.join(out), review

def load_clean(path):
    """a cleaned file as {set number: {'title': (shown, text), 'rows': [(id, kind, indent, text, joined ids)]}}"""
    sets, cur = {}, None
    for l in open(path, encoding='utf-8').read().split('\n'):
        m = re.match(r'^## (\d+)\s+(no title|title shown: (.*)|title not shown: (.*))$', l)
        if m:
            cur = int(m.group(1)); sets[cur] = dict(title=(m.group(3) is not None, m.group(3) or m.group(4) or ''), rows=[]); continue
        m = re.match(r'^(\d+/[\d.]+(?:\+\d+/\d+)*)\s+(h|p|x|-+)\s+(.*)$', l)
        if m and cur is not None:
            ids = m.group(1).split('+'); kind = m.group(2)
            sets[cur]['rows'].append(dict(id=ids[0], also=ids[1:], kind='li' if kind.startswith('-') else kind,
                                          ind=len(kind) - 1 if kind.startswith('-') else 0, text=m.group(3)))
    return sets

def reapply(text, v, decided, corrections):
    """a version written again keeps the owner's decisions on it and its accepted corrections (code review of #12: else
    the build's word check fails, and the review page never asks again)"""
    ls = text.split('\n')
    for k, l in enumerate(ls):
        m = re.match(r'^(\S+)(\s+)(h|p|x|-+)(\s+)(.*)$', l)
        if not m or not re.match(r'\d+/', m.group(1)): continue
        lid, kind, t = m.group(1).split('+')[0], m.group(3), m.group(5)
        dk = decided.get((v, lid))
        if dk in ('-', '--', 'p', 'h', 'x'): kind = dk
        elif dk == 'bold': t = t.replace('\\*\\*', '**')
        for b, a in corrections.get((v, lid), []):
            if b in t: t = t.replace(b, a, 1)
            else: print(f'{v} {lid}: correction "{b}" no longer in the line: fix by hand')
        ls[k] = f'{m.group(1):<10} {kind:<4} {t}'
    return '\n'.join(ls)

if __name__ == '__main__':
    d = os.path.join(harvest, 'notes', 'versions'); cd = os.path.join(harvest, 'notes', 'clean'); os.makedirs(cd, exist_ok=True)
    vs = args or sorted((f[:-5] for f in os.listdir(d) if f.endswith('.json')), key=lambda v: [int(x) for x in v.split('.')])
    rp = os.path.join(cd, 'review.tsv')
    old = [l.rstrip('\n').split('\t') for l in open(rp, encoding='utf-8')][1:] if os.path.exists(rp) else []
    old = [r + [''] * (7 - len(r)) for r in old if r and r[0]]
    decided = {(r[0], r[1]): r[6] for r in old if r[6]}                    # the owner's answers so far
    cp = os.path.join(cd, 'corrections.tsv')
    corrections = {}
    for l in (open(cp, encoding='utf-8').read().split('\n')[1:] if os.path.exists(cp) else []):
        c = l.split('\t')
        if len(c) >= 6 and c[5] == 'accepted': corrections.setdefault((c[0], c[1]), []).append((c[2], c[3]))
    keep = [r for r in old if r[0] not in vs or not force and os.path.exists(os.path.join(cd, f'{r[0]}.md'))]
    wrote, review = 0, []
    for v in vs:
        j = json.load(open(os.path.join(d, f'{v}.json'), encoding='utf-8'))
        if not j['notes']: continue
        p = os.path.join(cd, f'{v}.md')
        if os.path.exists(p) and not force: continue
        text, rv = clean(v, j)
        text = reapply(text, v, decided, corrections)
        open(p, 'w', encoding='utf-8', newline='\n').write(text)
        review += [list(x) + [decided.get((x[0], x[1]), '')] for x in rv]; wrote += 1
    with open(rp, 'w', encoding='utf-8', newline='\n') as f:
        f.write('version\tline\tkind\tquestion\tsuggestion\ttext\tdecision\n')
        for r in keep + review: f.write('\t'.join(c.replace('\t', ' ') for c in r) + '\n')
    print(f'clean notes: {wrote} written; {sum(1 for r in review if not r[6])} new questions for the owner (clean/review.tsv)')
