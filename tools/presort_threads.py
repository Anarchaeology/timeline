# Pre-sorts candidate patch threads into keep / drop / unsure, for review by hand.
# The rule being approximated: keep what someone researching Anarchy Online's patch history would want, meaning
# Funcom's notes and announcements, test-server reports, when-is-it-out threads, reactions to a patch, and bugs or
# changes tied to a build. Drop wish lists and threads where "patch" or a number is incidental.
#
#   python presort_threads.py legacy CANDIDATES.tsv THREADDIR OUT.tsv
#     CANDIDATES.tsv: legacy_patch_threads.tsv; THREADDIR: the forum archive's published thread\ folder
#
# OUT.tsv columns: id, suggestion (keep | drop | unsure), score, reasons, board, started, pages, title.
# The suggestion is only a starting point; the owner's marks are what count.
import sys, re, os, html

VER = r'(?<![\d.$])(?:1[0-9]\.\d{1,2}(?:\.\d{1,2}){0,2})(?![\d%]|\.\d)'
strong_title = re.compile(VER + r'|patch ?notes|build ?notes|update notes|release notes|preliminary|test ?live|test ?server|on test\b|'
                          r'hot ?fix|downtime|patch ?day|patching day|server (?:side )?patch|client (?:side )?patch|patch(?:ed)? today|'
                          r'(?:new|this|last|latest|the|next|todays?|recent|upcoming|current) patch|patch (?:is )?(?:out|live|delayed|tomorrow|tonight)|'
                          r'(?:since|after|before|post|in|with) (?:the )?(?:last |new |latest )?patch|patched|nerfed|stealth (?:nerf|change)|undocumented|'
                          r'not in the (?:patch )?notes|changes? (?:in|to|from|since)\b', re.I)
weak_title = re.compile(r'\bpatch|\bnerf|\bboost|\bfix(?:ed|es)?\b|\bbug|\bbroken|\bchang|\bnotes?\b|\bETA\b|when (?:will|is|do)|\bout yet|'
                        r'\bupdate|\bthank(?:s| you) funcom|\bdev(?:eloper)?s?\b', re.I)
patch_title = re.compile(r'\bpatch(?:es|ing|ed)?\b|\bETA\b|\bout yet|when (?:will|is|do)\b', re.I)
wish_title = re.compile(r'please|\bplz\b|\bpls\b|suggest|idea|proposal|wish|should|\bneeds?\b|\bwant\b|\badd\b|request|how about|'
                        r'why not|\bmake\b|\bgive\b|\bbring back|petition|fix (?:the|this|my)\b|ffs|\?\?', re.I)
incidental = re.compile(r'eye ?patch|patch of|clan patch|org patch|patch kit|eyepatch|dirt patch|patches? on (?:his|her|my)', re.I)
joke = re.compile(r'\*\*joke\*\*|\bjoke\b|pornstar|parody|fake patch', re.I)
strong_body = re.compile(VER + r'|patch ?notes|build ?notes|preliminary|test ?live|test ?server|on test\b|live servers?|went live|is live|'
                         r'hot ?fix|downtime|patch(?:ed)? (?:today|yesterday|tonight|tomorrow)|(?:since|after) (?:the )?(?:last |new |latest )?patch|'
                         r'(?:this|the new|the last|latest|today\'?s|yesterday\'?s) patch|patched|nerfed|undocumented', re.I)
quote_rx = re.compile(r'<blockquote.*?</blockquote>', re.S)

def first_post(path):
    try:
        s = open(path, encoding='utf-8').read()
    except OSError:
        return ''
    m = re.search(r'<div class="message">(.*?)</div>(?:<div class="sig">|</td>)', s, re.S)
    if not m: return ''
    body = m.group(1)
    quoted = ' '.join(quote_rx.findall(body))                         # quoted notes count too
    text = html.unescape(re.sub(r'<[^>]+>', ' ', body + ' ' + quoted))
    return re.sub(r'\s+', ' ', text)

def score(title, board, body):
    reasons, s = [], 0
    if joke.search(title): return -5, ['joke']
    if incidental.search(title): return -5, ['incidental "patch"']
    if strong_title.search(title): s += 3; reasons.append('title: ' + strong_title.search(title).group(0).strip())
    elif patch_title.search(title): s += 2; reasons.append('title: ' + patch_title.search(title).group(0).strip())
    elif weak_title.search(title): s += 1; reasons.append('title: ' + weak_title.search(title).group(0).strip())
    if board in ('Test Server Discussions', 'Test Server Bugs'): s += 3; reasons.append('test-server board')
    hits = {m.group(0).lower().strip() for m in strong_body.finditer(body)}
    if hits:
        s += 2 if len(hits) == 1 else 3; reasons.append('post: ' + ', '.join(sorted(hits)[:4]))
    if board == 'Next patch' and patch_title.search(title): s += 1; reasons.append('patch board')
    if wish_title.search(title) and s < 3: s -= 2; reasons.append('wish: ' + wish_title.search(title).group(0).strip())
    if len(body) > 3000 and hits: s += 1; reasons.append('long post')   # pasted notes, long write-ups of changes
    return s, reasons

# The later forum (2004-2016, saved by the Wayback Machine as forums-archive.anarchy-online.com, vBulletin 4): its
# boards say a lot. Funcom's Update Notes board is the notes themselves; the boards made for each update ("18.3
# Update Forum", "Update Series 16.3.x"), Testlive Announcements and the pre-update archives hold the patch talk.
TECH = re.compile(r'patch(?:er|ing)?\s*(?:failed|fails?|problems?|errors?|stuck|issues?|trouble|won\'?t|not working)|'
                  r'(?:failed|can\'?t|cannot|unable to|trouble|problems?) (?:to )?(?:patch|download|install|update)|'
                  r'patcher|downloader|launcher|checking patch servers|download(?:ing)? (?:the )?patch|how many patches|'
                  r'missing xpacs?|install', re.I)
APRIL = re.compile(r'april fool', re.I)
ANNOUNCE = re.compile(r'servers? (?:are |is )?(?:coming|going|brought) down|server (?:downtime|maintenance|update|restart)|'
                      r'downtime (?:for|today|tomorrow)|maintenance (?:and|today|tomorrow)', re.I)
OFFICIAL_BOARD = re.compile(r'^update notes$', re.I)
PATCH_BOARD = re.compile(r'update forum|update series|testlive|test ?server|pre-update|patch archives?', re.I)

def later_threads(folders):
    """(id, board, started, author, pages, title, first post text) for each thread downloaded into the folders."""
    by_id = {}
    for folder in folders:
        done = os.path.join(folder, 'done.tsv')
        if not os.path.exists(done): continue
        for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
            m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
            if not m: continue
            t = by_id.setdefault(m.group(1), {'pages': 0, 'first': None})
            t['pages'] += 1
            if not re.search(r'/page\d+$', r[1]) and not t['first']: t['first'] = os.path.join(folder, 'files', r[8])
    for tid, t in by_id.items():
        if not t['first']: continue
        s = open(t['first'], encoding='utf-8', errors='replace').read()
        tt = re.search(r'<title>(.*?)</title>', s, re.S)
        boards = re.findall(r'class="navbit"><a href="forumdisplay\.php\?\d+-[^"]*">([^<]*)</a>', s)
        dd = re.search(r'class="date"[^>]*>(.*?)</span>', s, re.S)
        who = re.search(r'member\.php\?\d+-([^"&]+)"', s)
        b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', s, re.S)
        body = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b.group(1)))) if b else ''
        started = ''
        if dd:
            d = re.sub(r'<[^>]+>|&nbsp;', ' ', dd.group(1))
            m = re.search(r'(\w{3})\w* (\d+)\w*, (\d{4})', d)
            if m:
                mon = 'jan feb mar apr may jun jul aug sep oct nov dec'.split().index(m.group(1)[:3].lower()) + 1
                started = f'{m.group(3)}-{mon:02d}-{int(m.group(2)):02d}'
        title = html.unescape(tt.group(1)).strip() if tt else ''
        if not b and re.search(r'not logged in or you do not have permission|No Thread specified', s):
            # Funcom's 2025 archive served an error page for this thread (hidden or deleted); its title is only in
            # the address ("showthread.php?612718-patch-issue")
            slug = re.search(rf'showthread\.php\?{tid}-([^"&/\s]+)', s) or re.search(r'-(.+)__\d{14}', t['first'])
            title = (slug.group(1).replace('-', ' ') if slug else title) + ' [saved copy is an error page]'
            body = 'ERRORPAGE'
        yield (tid, html.unescape(boards[-1]) if boards else '?', started, who.group(1) if who else '?', t['pages'],
               title, body)

mode = sys.argv[1]
res = []
if mode == 'legacy':
    cand, tdir, out = sys.argv[2:5]
    rows = [l.rstrip('\n').split('\t') for l in open(cand, encoding='utf-8') if not l.startswith('#')]
    for r in rows:
        tid, board, started, author, pages, why, title = r
        body = first_post(os.path.join(tdir, f'{tid}.html'))
        sc, reasons = score(title, board, body)
        sug = 'keep' if sc >= 3 else 'drop' if sc <= -1 or (sc == 0 and why == 'board') else 'unsure'
        if sug == 'drop' and any(x.startswith('post:') for x in reasons): sug = 'unsure'   # the first post talks about a build
        res.append((tid, sug, sc, '; '.join(reasons), board, started, pages, title))
elif mode == 'funcom':
    #   python presort_threads.py funcom HARVEST OUT.tsv
    # forums.funcom.com (AO's forum from May 2018), read live: HARVEST/funcomforum/topics.tsv lists its AO topics,
    # HARVEST/funcomforum/topics/<id>.json the fetched ones (the patch-related candidates); HARVEST/announcements
    # the AO Announcements category. Ids are the forum's topic ids; the slug goes in the reasons' place for links.
    import json, csv
    def first_text(path):
        try: d = json.load(open(path, encoding='utf-8'))
        except Exception: return '', ''
        p = (d.get('post_stream', {}).get('posts') or [{}])[0]
        return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', p.get('cooked', '')))), d.get('slug', '')
    seen = set()
    for folder, table in (('funcomforum', 'topics.tsv'), ('announcements', 'topics.tsv')):
        tpath = os.path.join(harvest_arg := sys.argv[2], folder, table)
        if not os.path.exists(tpath): continue
        for r in csv.DictReader(open(tpath, encoding='utf-8'), delimiter='\t'):
            tid = r['id']
            jpath = os.path.join(harvest_arg, folder, 'topics', tid + '.json')
            if tid in seen or not os.path.exists(jpath): continue
            seen.add(tid)
            body, slug = first_text(jpath)
            board = r.get('category') or 'Announcements'
            started = (r.get('created') or '')[:10]
            title = r['title']
            sc, reasons = score(title, board, body)
            if board == 'Patch Notes': sc += 5; reasons.append("Funcom's Patch Notes category")
            elif board == 'Testlive Discussion': sc += 2; reasons.append('testlive category')
            if ANNOUNCE.search(title) or re.search(r'hot ?fix|server (?:update|downtime|maintenance|restart)', title, re.I):
                sc += 3; reasons.append('downtime/update announcement')
            if TECH.search(title) and not re.search(VER + r'|notes', title, re.I): sc -= 4; reasons.append('patcher/download trouble')
            sug = 'keep' if sc >= 3 else 'drop' if sc <= -1 else 'unsure'
            res.append((tid, sug, sc, '; '.join(reasons) or '-', board, started, r.get('posts', ''), title, slug))
    out = sys.argv[3]
else:
    #   python presort_threads.py later HARVEST OUT.tsv    (threads in HARVEST/forum and HARVEST/forum_retry)
    harvest, out = sys.argv[2:4]
    for tid, board, started, author, pages, title, body in later_threads(
            [os.path.join(harvest, 'forum'), os.path.join(harvest, 'forum_retry')]):
        if body == 'ERRORPAGE':
            res.append((tid, 'drop', -9, 'saved copy is an error page (hidden or deleted thread); no other copy saved',
                        board, started, pages, title)); continue
        sc, reasons = score(title, board, body)
        named = re.search(VER + r'|notes|preliminary|test ?live', title, re.I)    # names a build or its notes
        if ANNOUNCE.search(title):                     # "All servers are coming down in 60 minutes for an update"
            named = named or ANNOUNCE.search(title); sc += 2; reasons.append('downtime/update announcement')
        if OFFICIAL_BOARD.search(board.strip()): sc += 5; reasons.append("Funcom's Update Notes board")
        elif PATCH_BOARD.search(board): sc += 2; reasons.append('patch board')
        # trouble installing or downloading a patch is not patch history ("Patcher/Downloader stuck at 90%")
        if TECH.search(title) and not named: sc -= 4; reasons.append('patcher/download trouble')
        # a wish list stays a wish list on a patch board, unless it names a build
        if wish_title.search(title) and not named and 'patch board' in reasons: sc -= 2
        sug = 'keep' if sc >= 3 else 'drop' if sc <= -1 else 'unsure'
        if APRIL.search(title): sug = 'unsure'; reasons.append("April Fools (Funcom's jokes may still be history)")
        if sug == 'drop' and any(x.startswith('post:') for x in reasons): sug = 'unsure'
        res.append((tid, sug, sc, '; '.join(reasons), board, started, pages, title))
res.sort(key=lambda x: (x[5], int(x[0])))
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('# id\tsuggestion\tscore\treasons\tboard\tstarted\tpages\ttitle\n')
    for x in res: f.write('\t'.join(map(str, x)) + '\n')
from collections import Counter
print(Counter(x[1] for x in res))
