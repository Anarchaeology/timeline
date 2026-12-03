# Sorts the candidate patch threads by the owner's taste, learned from their calibration marks (29 Nov 2026):
# keep a thread tied to a specific patch whose people actually discuss game mechanics (professions, nanos, skills,
# balance), the kind of thing theorycrafters and people rebuilding the game would want; drop whining, wishes and
# trolls, speculation about a coming patch, logistics (patch days, downtime, test-server access), database-update
# threads, bug reports that don't touch balance or play, and one person's thoughts with no discussion.
#   python -I taste_sort.py HARVEST FORUM_THREADS OUT.tsv SOURCE=PRESORT.tsv ...
# Reads each whole thread (the 2001-03 forum from FORUM_THREADS, the downloaded 2004+ pages, the saved
# forums.funcom.com topics) and puts each in one bin:
#   funcom  Funcom's own notes and announcements: kept (the owner: "official forum posts from funcom are relevant")
#   keep    names a patch version, talks mechanics (2+ terms), 2+ people
#   cut     no patch version named in the title or opening post, or no discussion (one person), or a whine, wish,
#           speculation, logistics, database or plain bug thread with little mechanics talk
#   review  the rest
# OUT.tsv: source, id, bin, reasons, versions, mechanics terms, people, posts, started, board, title.
import sys, os, re, gzip, json, html, collections, csv

harvest, forum_threads, out = sys.argv[1:4]
sources = [a.split('=', 1) for a in sys.argv[4:]]

VER = re.compile(r'(?<![\d.$])1[1-8]\.\d{1,2}(?:\.\d{1,3}){0,2}(?![\d%])')
MECH = re.compile(r"\b(?:adventurers?|advys?|agents?|bureaucrats?|crats?|doctors?|docs?|enforcers?|enfs?|engineers?|engis?|"
                  r"fixers?|keepers?|martial artists?|MAs?|meta-?physicists?|MPs?|nano-?technicians?|NTs?|shades?|soldiers?|sols?|"
                  r"traders?|nanos?|nano programs?|perks?|skills?|damage|dmg|attack rating|\bAR\b|heals?|healing|crits?|critical|"
                  r"agg(?:/| )?def|implants?|symbiants?|weapons?|armou?r|resists?|resistance|dimach|NCU|buffs?|debuffs?|nerf(?:s|ed)?|"
                  r"boost(?:s|ed)?|stats?|caps?|\bIP\b|title levels?|pvp|fling|burst|full ?auto|aimed shot|sneak attack|brawl|"
                  r"fast attack|pets?|init(?:iative)?|recharge|evades?|reflects?|absorbs?|shields?|HoTs?|DoTs?|roots?|snares?|calms?|"
                  r"mezz?|procs?|breeds?|ability|abilities|specials?|team|tower|notum|research|aggro|hit chance|attack speed|"
                  r"treatment|first aid|nano ?cost|range|duration|formula)\b", re.I)
# (tried 30 Nov: adding tokens, loot, missions, items, names and the like here won 3 of your survivors keeps and lost 7
# of your drops, so the word list stays combat-only and your marks carry those threads)
WHINE = re.compile(r"whine|ffs|wtf|\bsucks?\b|\bplz\b|\bpls\b|please|why not|should\b|petition|unfair|ruin|\bquit|rip\b|"
                   r"\bnerf (?:the |all )?\w+s\b|we need|give us|bring back|make .* (?:better|viable)|lol\b|:\(|\?\?|"
                   r"retard|damn|stupid|crap|garbage|\blame\b|a joke\b|are a joke|pathetic|\bidiots?\b", re.I)
# Wishes for a change (round 2: "Make NT nukes crit", "Enfs need new toys", "what I want in 14.0"); changes that never
# happened are no history, but one wishlist per profession per era with the best discussion is worth keeping
WISH = re.compile(r"\bshould\b|\bmake\b|\bneeds?\b|\bwant\b|\bgive\b|\bwish|suggest|possible|what about|gonna|would like|"
                  r"how about|please|\bplz\b|new toys|\bget a\b|deserve", re.I)
# Reactions to a change that happened (round 2 kept "Nice un needed nerf", "Raised Outdoor XP?", "Vektor Change?",
# "best Agent weapon post patch"), even when no version is named
REACT = re.compile(r"post[- ]?patch|(?:after|since) (?:the )?(?:last |new |latest |recent )?patch|this patch|last patch|"
                   r"(?:got|been|was|were|is|are) (?:nerfed|boosted|changed|raised|lowered|removed|added|reduced|increased)|"
                   r"\bnerfed\b|\bchanged?\b|\braised\b|\blowered\b|no longer|now (?:does|is|has|can|gives|takes)|un ?needed nerf", re.I)
PROFS = {'adventurer': r'adv', 'agent': r'agent', 'bureaucrat': r'crat|bureaucrat', 'doctor': r'\bdocs?\b|doctor',
         'enforcer': r'\benfs?\b|enforcer', 'engineer': r'engi', 'fixer': r'fixer', 'keeper': r'keeper',
         'martial artist': r'\bMAs?\b|martial', 'meta-physicist': r'\bMPs?\b|meta', 'nano-technician': r'\bNTs?\b|nano-?tech',
         'shade': r'shade', 'soldier': r'\bsols?\b|soldier', 'trader': r'trader'}
SPEC = re.compile(r"what(?:'s| is| will)? (?:be )?(?:in|on) (?:the )?(?:new|next|upcoming) patch|next patch|\bETA\b|when (?:will|is|do)|"
                  r"any news|will we|coming soon|rumou?r", re.I)
LOGI = re.compile(r"weekend|downtime|servers? (?:down|up)|patch ?day|patching|patcher|download|maintenance|one server at a time|"
                  r"test ?server (?:forum|access|invite)|invite-only|\blag\b|login|log in|german|french|\bEU\b|"
                  r"before .{0,20}server|region", re.I)
DB = re.compile(r"\bDB\b|datab|data ?base|items? list|item ?db", re.I)      # "14.2 databse up at AG"
BUG = re.compile(r"\bbugs?\b|bugged|broken|not fixed|crash|glitch|doesn'?t work|stuck", re.I)
# Funcom's columns, wherever they were posted (round 3: a Monthly Development Update in Community Corner, "there's
# no world where we EVER drop something like this")
COLUMN = re.compile(r'monthly development update|friday with(?:out)? means|community update|developer interview|'
                    r'letter from the game director|entwickler ?update|development update', re.I)
DOWNNOTICE = re.compile(r'downtime|maintenance|servers? (?:are |is |will )?(?:be )?(?:coming|going|brought|taken) down|'
                        r'server (?:update|restart|downtime|maintenance)|\brestart|reboot|emergency patch|^hotfix\b|hot ?fix:|'
                        r'coming down', re.I)
NOBOARD = re.compile(r'tech help|technical issues|technische|bug reports?|editor news|support', re.I)
GUIDE = re.compile(r'\bguide\b', re.I)
OFFICIAL_BOARD = re.compile(r'^(?:update notes|patch notes|announcements|testlive announcements.*)$', re.I)
STAFF = {'cz', 'silirrion', 'means', 'genele', 'tarib', 'pharamond', 'kintaii', 'michizure', 'andyb', 'famine', 'ensane',
         'craig', 'morgan', 'gaute', 'vhab', 'lindelu', 'flaptoot', 'mstrbstrd', 'macrosun', 'anarrina'}

def text(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()

# Versions the patch inventory has no notes for (harvest/inventory: versions.tsv, decisions.tsv), where a thread may
# be the only source left
NO_NOTES = set()
_inv = os.path.join(harvest, 'inventory')
if os.path.exists(os.path.join(_inv, 'versions.tsv')):
    _dec = {r['version']: r['decision'] for r in csv.DictReader(open(os.path.join(_inv, 'decisions.tsv'), encoding='utf-8'), delimiter='\t')}
    for r in csv.DictReader(open(os.path.join(_inv, 'versions.tsv'), encoding='utf-8'), delimiter='\t'):
        live = [x for x in r['notes in'].split(', ') if x and 'preliminary' not in x]
        d = _dec.get(r['version'], '')
        if (not live and not r['dated list'] and not re.search(r'drop|skipped|test build|notes in|notes from|shared', d)) or 'not found' in d:
            NO_NOTES.add(r['version'])
def no_notes(v):
    p = v.split('.')
    if len(p) == 2 and len(p[1]) == 2 and (p[1][0] == '0' or int(p[0]) <= 13): p = [p[0], p[1][0], p[1][1]]
    p = [str(int(x)) for x in p][:3]
    while len(p) > 2 and p[-1] == '0': p.pop()
    return '.'.join(p) in NO_NOTES

# --- each thread's posts: [(author, text)] ---
posts = {}
for line in gzip.open(forum_threads, 'rt', encoding='utf-8'):
    t = json.loads(line)
    posts[('legacy', t['key'])] = [(p.get('a', ''), text(p.get('h', ''))) for p in t['posts']]
POST = re.compile(r'<li class="postbit[^"]*" id="post_(\d+)">(.*?)</li>\s*(?=<li class="postbit|</ol>)', re.S)
for sub in ('forum', 'forum_retry'):
    done = os.path.join(harvest, sub, 'done.tsv')
    if not os.path.exists(done): continue
    pages = collections.defaultdict(list)
    for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
        m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if m: pages[m.group(1)].append((0 if not re.search(r'/page\d+$', r[1]) else int(re.search(r'/page(\d+)$', r[1]).group(1)), r[8]))
    for tid, ps in pages.items():
        got = posts.setdefault(('later', tid), [])
        if got: continue
        for _, f in sorted(ps):
            s = open(os.path.join(harvest, sub, 'files', f), encoding='utf-8', errors='replace').read()
            for pid, p in POST.findall(s):
                who = re.search(r'member\.php\?\d+-([^"&]+)"', p)
                b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', p, re.S)
                if b: got.append((who.group(1) if who else '?', text(b.group(1))))
for folder in ('funcomforum', 'announcements'):
    d = os.path.join(harvest, folder, 'topics')
    if not os.path.isdir(d): continue
    for f in os.listdir(d):
        try: j = json.load(open(os.path.join(d, f), encoding='utf-8'))
        except Exception: continue
        posts.setdefault(('funcom', f[:-5]), [(p.get('username', ''), text(p.get('cooked', ''))) for p in j.get('post_stream', {}).get('posts', [])])

rows, wish_pool = [], []
for src, path in sources:
    for l in open(path, encoding='utf-8'):
        if l.startswith('#'): continue
        r = l.rstrip('\n').split('\t')
        tid, board, started, title = r[0], r[4], r[5], r[7]
        ps = posts.get((src, tid), [])
        first = ps[0][1] if ps else ''
        opener = (ps[0][0] if ps else '').lower()
        people = len({a.lower() for a, _ in ps if a})
        vers = sorted(set(VER.findall(title) + VER.findall(first[:1500])))
        later_vers = sum(1 for _, t in ps[1:] if VER.search(t))        # posts after the first that name a version
        mech = sorted({m.lower() for m in MECH.findall(title + ' ' + ' '.join(t for _, t in ps)[:20000])})
        tags = [n for n, rx in (('whine', WHINE), ('speculation', SPEC), ('logistics', LOGI), ('database', DB), ('bug', BUG))
                if rx.search(title)]
        reasons = []
        staff_in = any(a.lower() in STAFF for a, _ in ps[1:])           # Funcom replied in the thread
        numbers = len(re.findall(r'(?<![\w.])\d{2,}(?:\.\d+)?%?(?![\w.])', first[:3000]))   # concrete figures in the opening post
        changes = len(re.findall(r'(?:^|\s)[-*•]\s|\bfixed\b|\bchanged?\b|\badded\b|\bremoved\b|\bno longer\b|\bincreased\b|'
                                 r'\breduced\b', first, re.I))
        if DOWNNOTICE.search(title) and len(first.split()) < 200 and changes < 4:
            # a downtime, maintenance or restart notice with no change list: dating evidence (the inventory reads it),
            # nothing for a reader (owner, 30 Nov: "dating decisions are separate")
            b = 'cut'; reasons.append('downtime/maintenance notice, no change list (dating evidence only)')
        elif re.search(r'monatliches|entwickl', title, re.I):
            # German copies of Funcom's columns (owner, 30 Nov: dropped "Monatliches Entwicklungs Update - 1. Oktober
            # 2012", then "drop them" for the rest): the English originals are kept
            b = 'cut'; reasons.append('German copy of a Funcom column (the English one is kept)')
        elif (OFFICIAL_BOARD.search(board.strip()) or COLUMN.search(title)
                or (opener in STAFF and (vers or re.search(r'notes|update|patch', title, re.I)))):
            b = 'funcom'; reasons.append('Funcom notes, announcement or column')
        elif r[1] == 'drop' and int(r[2]) <= -5:
            b = 'cut'; reasons.append('presort: ' + r[3])
        elif 'database' in tags:
            b = 'cut'; reasons.append('database-update thread')
        elif started[5:10] == '04-01':
            b = 'cut'; reasons.append('started on April 1 (round 2: "an april fools thread--useless")')
        elif NOBOARD.search(board) or (not vers and GUIDE.search(title)):
            b = 'cut'; reasons.append('tech support, bug reports, editor news or a general guide (round 3)')
        elif not vers and WISH.search(title) and not REACT.search(title):
            b = 'cut'; reasons.append('wish for a change, no version named')
            wish_pool.append((len(rows), people, title, started))
        elif not vers and (REACT.search(title) or REACT.search(first[:1500])) and len(mech) >= 10 and people >= 5:
            b = 'review'; reasons.append(f'reacts to a change that happened, no version named; {numbers} figures in the opening post')
        elif not vers and later_vers >= 2 and len(mech) >= 5:
            # round 3 kept 5 of 6 of these, but the survivors marks dropped 8 ("Guild Appartments", "Aomd 1.4.1"): review
            if LOGI.search(title) or SPEC.search(title): b = 'cut'; reasons.append('version only in later posts, and logistics or speculation')
            else: b = 'review'; reasons.append(f'a version named in {later_vers} later posts, mechanics talk, discussion')
        elif not vers:
            b = 'cut'; reasons.append('no patch version named')
        elif people < 2:
            b = 'cut'; reasons.append('no discussion (one person)')
        elif len(mech) < 2:
            # round 3 dropped all twelve ("13.1 patch notes?", "Delayed", "14.4 Tomorrow", "Thank You for 17.9.1"), but
            # "unless this is the only source we have": kept for review when a version it names has no notes found
            # (only threads about the notes themselves: patching trouble is dating evidence, not reading)
            bare = [v for v in vers if no_notes(v)] if re.search(r'notes', title, re.I) else []
            if bare: b = 'review'; reasons.append(f'says little about the game, but may be the only source for {", ".join(bare)}')
            else: b = 'cut'; reasons.append('procedural: names a version but says almost nothing about the game')
        elif {'whine', 'speculation', 'logistics', 'bug'} & set(tags):
            # round 3 kept 1 of 6, the one where Funcom's replies show "funcom thought processes"
            if staff_in: b = 'review'; reasons.append(', '.join(tags) + ', but Funcom replied in it')
            # a grumble about a patch named in the title is patch history (survivors marks kept "PVP Stuns in 13.6...")
            elif VER.search(title): b = 'review'; reasons.append(', '.join(tags) + ' about a version named in the title')
            else: b = 'cut'; reasons.append(', '.join(tags) + ' (round 3)')
        else:
            b = 'keep'; reasons.append('patch version, mechanics talk, discussion')
        rows.append((src, tid, b, '; '.join(reasons), ' '.join(vers), str(len(mech)), str(people), str(len(ps)), started, board, title))

# Profession wishlists (round 2: "we can keep one of these per prof per era, whatever has the best discussion"). The
# most people isn't the best discussion (round 2 kept "NT's should get a patch", 33 people, and dropped "Make NT nukes
# crit", 36), so the three most-discussed of each profession and era go back to review for the owner to choose.
def era(d): y = int(d[:4]) if d[:4].isdigit() else 0; return '2001-03' if y <= 2003 else '2004-08' if y <= 2008 else '2009-17' if y <= 2017 else '2018+'
cands = collections.defaultdict(list)
for i, people, title, started in wish_pool:
    for prof, rx in PROFS.items():
        if re.search(rx, title, re.I) and people >= 5: cands[(prof, era(started))].append((people, i))
for (prof, e), lst in cands.items():
    for people, i in sorted(lst, reverse=True)[:3]:
        x = rows[i]
        if x[2] == 'cut':
            rows[i] = x[:2] + ('review', f'one of the three most-discussed {prof} wishlists of {e} ({x[6]} people)') + x[4:]

# The owner's own marks win over every rule: HARVEST/calibration_marks_*.tsv (exported from the review pages)
LABEL = {'2001-03 archive': 'legacy', '2004+ download': 'later', '2018+ forums.funcom.com': 'funcom'}
owner = {}
for f in sorted(os.listdir(harvest)):
    if re.fullmatch(r'(?:calibration|survivors)_marks_\d+\.tsv', f):
        cal = f.startswith('calibration')        # calibration pages start blank, so every mark there is a decision
        for m in csv.DictReader(open(os.path.join(harvest, f), encoding='utf-8'), delimiter='\t'):
            if m.get('mark') not in ('keep', 'drop'): continue
            # on other pages a thread left at its suggestion may not have been looked at: only changes and reasons count
            if not cal and not m.get('reason') and m['mark'] == ('' if m['suggestion'] == 'unsure' else m['suggestion']): continue
            owner[(LABEL.get(m['source'], m['source']), m['id'])] = (m['mark'], m.get('reason', ''))
for i, x in enumerate(rows):
    if (x[0], x[1]) in owner:
        mark, why = owner[(x[0], x[1])]
        rows[i] = x[:2] + ('keep' if mark == 'keep' else 'cut', f'owner marked {mark}' + (f': {why[:120]}' if why else '')
                           + f' [rules said {x[2]}: {x[3][:80]}]') + x[4:]

with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('source\tid\tbin\treasons\tversions\tmechanics terms\tpeople\tposts\tstarted\tboard\ttitle\n')
    for x in rows: f.write('\t'.join(x) + '\n')
c = collections.Counter(x[2] for x in rows)
print(len(rows), 'threads:', dict(c))
for era, lo, hi in (('2001-03', '0', '2004'), ('2004-08', '2004', '2009'), ('2009-17', '2009', '2018'), ('2018+', '2018', '9999')):
    e = collections.Counter(x[2] for x in rows if lo <= x[8][:4] < hi)
    print(f'  {era}: {dict(e)}')
