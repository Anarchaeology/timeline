# The patch inventory: every Anarchy Online version named in the harvested sources, with where its notes are and
# what dates the sources give it.
#   python -I inventory.py HARVEST FORUM_THREADS OUT
# HARVEST is anarchaeology-patch-notes/harvest; FORUM_THREADS is the 2001-2003 forum's build input
# (ao_forum_harvest/threads.jsonl.gz); OUT is a folder for:
#   evidence.tsv   one line per (version, source): kind, date, how the date was found, where, title or heading
#   versions.tsv   one line per version: its notes sources and its best date, with the other dates beside it
# Sources, and what each gives:
#   launcher       harvest/launcher/N.html (the live launcher's 51 series): notes; a date only where the notes say one
#   funcom         harvest/ (Funcom's site 2001-2007): content/game/inproduction/live/old/<ver>.html and the live and
#                  test server pages carry notes; content/downloads/patches/ names versions; dates are when the Wayback
#                  Machine saved the page, so only "by then"
#   grey           harvest/later/ (Funcom's site 2007-2015): release-note articles; the site's news lists date each
#                  article ("listed"), otherwise the save date
#   snapshot       harvest/later/pages "launcher patches": later saved copies of the launcher's notes; save dates
#   forum 2001-03  FORUM_THREADS: thread titles naming a version, with the first post's date
#   forum later    harvest/forum (+ forum_retry): page 1 of the post-2003 patch threads, title and first post's date
import sys, os, re, gzip, json, html, collections
from datetime import datetime, timedelta

harvest, forum_threads, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # (python -I leaves the script folder out)
from aover import *


# Threads about notes before they went live: their dates come before the release, so they only say "not before"
TEST = re.compile(r'test ?live|test ?server|pre-update|next patch|preliminary|\bupcoming\b|\bin progress\b', re.I)


evidence = []          # version, build, as written, source, kind, date, date_how, where, text
def add(v, source, kind, date, how, where, text):
    key, build = norm(v)
    evidence.append((key, build, v, source, kind, date, how, where, re.sub(r'\s+', ' ', text)[:160]))

# --- launcher: harvest/launcher/N.html ---
unversioned = []      # launcher series that name no version at all
notesets = []         # every launcher heading: series number, series title, heading, version(s), date
funcom_lists = {}     # Funcom's own notes pages' dated lists: date -> (page, heading)
dlists = []           # every saved list of patches (Funcom's download pages, the launcher's later copies): date, versions
for n in range(1, 52):
    p = os.path.join(harvest, 'launcher', f'{n}.html')
    if not os.path.exists(p): continue
    s = open(p, encoding='utf-8', errors='replace').read()
    title = html.unescape(re.search(r'<h3>(.*?)</h3>', s, re.S).group(1)).strip()
    body = lines_of(s[s.find('<h3>'):])
    # Headings name a version, a date, or both (a date line, then the version within a few lines). A heading with a
    # date but no version is a dated update of the version named last on the page (or in its title).
    heads = [(i, l) for i, l in enumerate(body) if len(l) <= 100 and heading.match(l.replace('*', ''))]
    page_v = (versions(title) or [''])[0]
    last_v, pending, seen = page_v, None, set()
    for k, (i, l) in enumerate(heads):
        d, rest = find_date(l)
        vs = versions(rest)
        y = NO_YEAR.search(l) if not d and not vs else None
        if y:                                               # "Changes December 20th:": the year is worked out later
            d = f'????-{MON[y.group(1)[:3].lower()]:02d}-{int(y.group(2)):02d}'
            rest = re.sub(r'\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b,?', '', l[:y.start()] + l[y.end():], flags=re.I)
        if not vs and d:
            nxt = heads[k + 1] if k + 1 < len(heads) else None
            # a date alone ("Wednesday June 2nd 2004") or "Update <date>" right above "Version 15.3.2", not an update's title
            bare = not re.sub(r'[\W_]+|\b(?:client|side|update)\b', '', rest, flags=re.I)
            if bare and nxt and nxt[0] == i + 1 and versions(find_date(nxt[1])[1]) and not find_date(nxt[1])[0]:
                pending = d; continue                       # the version follows on the very next line
            # the update's own date, not its version's first release
            if last_v: add(last_v, 'launcher', 'notes', d, 'dated update', f'launcher {n}', f'{title}: {l} (dated update)')
            notesets.append((n, title, l, last_v, d))
            continue
        d = d or pending or ''
        pending = None
        if vs: notesets.append((n, title, l, ' '.join(dict.fromkeys(vs)), d))
        froms = range_starts(l)
        for v in vs:
            if v in froms: add(v, 'launcher', 'mention', '', '', f'launcher {n}', f'{title}: {l}'); continue
            if v in seen and not d: continue
            seen.add(v)
            add(v, 'launcher', 'notes', d, 'in the notes' if d else '', f'launcher {n}', f'{title}: {l}')
        if vs: last_v = vs[-1]
    for v in versions(title):
        if v not in seen: add(v, 'launcher', 'notes', '', '', f'launcher {n}', title)
    if not any(x[0] == n for x in notesets): notesets.append((n, title, title, page_v, ''))
    if not any(e[7] == f'launcher {n}' for e in evidence): unversioned.append((n, title))

# --- Funcom's site 2001-2007: harvest/done.tsv ---
for r in rows(os.path.join(harvest, 'done.tsv')):
    if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
    url, saved = html.unescape(r[1]), r[3]
    path = re.sub(r'^https?://[^/]+', '', url)
    s = open(os.path.join(harvest, 'files', r[8]), encoding='latin-1').read()
    where = f'funcom {path} ({saved[:8]})'
    m = re.search(r'/old/(\d+(?:_\d+)*)(?:_x)?\.html', path)
    if m and m.group(1).startswith('1') and m.group(1)[:2] in ('11', '12', '13', '14', '15', '16', '17'):
        v = m.group(1).replace('_', '.')
        # A version's page lists its updates newest first ("15_0_x.html" opens with 8 October 2003; 15.0 itself came
        # out 4 September), so the release is the earliest date on it
        # But a page named after a sub-version (14_4_2.html) holds the run leading to it (14.4, 14.4.1, 14.4.2), so with
        # several dates it can't date its own version, and only its save date counts.
        ds = sorted({x for x in (find_date(l)[0] for l in lines_of(s)[:400] if len(l) < 100) if x})
        sub = len(m.group(1).split('_')) > 2 and not m.group(0).endswith('_x.html') and not m.group(1).endswith('_0')
        d = ds[0] if ds and (len(ds) == 1 or not sub) else ''
        # (ranked below a patch file: a page's date may be a later update's, as 15_3.html's 11 December is 15.3.2's)
        add(v, 'funcom', 'notes', d or ts_date(saved), 'named with date' if d else 'saved by', where, f'old notes page {v}')
        continue
    kind = ('preliminary' if '/inproduction/test' in path else 'notes' if '/inproduction/live' in path or
            'messages/patch' in path else 'mention')
    seen = set()
    if re.search(r'downloads/patches|exepatch', path):
        dlists.append((ts_date(saved), {norm(v)[0] for l in lines_of(s) for v in versions(find_date(l)[1])}))
    if kind == 'notes':                               # Funcom's own dated lists ("Changes 06.06.02" on its 14.2 page)
        for l in lines_of(s):
            if len(l) < 60 and re.match(r'\W*changes\b', l, re.I) and not versions(find_date(l)[1]):
                d = find_date(l)[0]
                if d: funcom_lists.setdefault(d, (path, l.strip('* ')))
    for l in lines_of(s):
        if len(l) > 120: continue
        d, rest = find_date(l)
        froms = range_starts(rest)
        for v in versions(rest):
            if v in froms:                            # "11.0 - 13.2": only 13.2 gets the line's notes and date
                add(v, 'funcom', 'mention', ts_date(saved), 'saved by', where, l); continue
            if v in seen: continue
            seen.add(v)
            add(v, 'funcom', kind, d or ts_date(saved), 'in the notes' if d and kind != 'mention' else
                'named with date' if d else 'saved by', where, l)

# --- grey site 2007-2015: harvest/later/pages and articles ---
listed = {}                                   # func_id -> date the news lists give it
grey_files = []
for sub in ('pages', 'articles'):
    for r in rows(os.path.join(harvest, 'later', sub, 'done.tsv')):
        if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
        grey_files.append((sub, r))
        if 'frontend.cgi' not in r[1]: continue
        s = open(os.path.join(harvest, 'later', sub, 'files', r[8]), encoding='latin-1').read()
        for y, md, fid in re.findall(r'<span class="date">(\d{4})\.(\d\d\.\d\d)</span>\s*<br\s*/?>\s*<a href="[^"]*func_id=(\d+)', s):
            listed.setdefault(fid, f'{y}-{md.replace(".", "-")}')
articles_done = set()
for sub, r in grey_files:
    url = html.unescape(r[1])
    m = re.search(r'publish\.show.*?func_id=(\d+)', url)
    if not m or m.group(1) in articles_done: continue
    s = open(os.path.join(harvest, 'later', sub, 'files', r[8]), encoding='latin-1').read()
    t = re.search(r'<div class="content">\s*(?:<p>)?\s*<h1>(.*?)</h1>', s, re.S)
    if not t: continue
    articles_done.add(m.group(1))
    title = html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip()
    fid = m.group(1)
    kind = 'preview' if re.search(r'preview', title, re.I) else 'notes' if re.search(r'notes|update', title, re.I) else 'mention'
    d, how = (listed[fid], 'listed') if fid in listed else (ts_date(r[3]), 'saved by')
    if 2060 <= int(fid) <= 2082: how = 'republished'   # the old notes 13.2-17.3, put up again together in June 2007
    for v in dict.fromkeys(versions(title)):
        add(v, 'grey', kind, d, how, f'grey article {fid}', title)
    if kind != 'mention':                     # versions named inside the notes ("including the 18.1.2 update")
        body = s[t.end():t.end() + 4000]
        text = DATE_DOTS.sub(' ', html.unescape(re.sub(r'<[^>]+>', ' ', body)))   # 13.11.02 is a date, not a version
        for v in dict.fromkeys(versions(text)):
            if v not in versions(title): add(v, 'grey', 'mention', d, 'mentioned', f'grey article {fid}', f'{title} (named inside)')

# --- later saved copies of the launcher: harvest/later/pages "launcher patches" ---
first_seen = {}
for sub, r in grey_files:
    if sub != 'pages' or not r[9].startswith('launcher patches'): continue
    s = open(os.path.join(harvest, 'later', 'pages', 'files', r[8]), encoding='utf-8', errors='replace').read()
    dlists.append((ts_date(r[3]), {norm(v)[0] for l in lines_of(s) if len(l) <= 100 for v in versions(find_date(l)[1])}))
    for l in lines_of(s):
        if len(l) > 100: continue
        _, rest = find_date(l)
        froms = range_starts(rest)
        downloads = '/exepatch' in r[1]                 # the launcher's list of patch downloads: proof, not notes
        for v in versions(rest):
            kind = 'mention' if v in froms or downloads else 'notes'
            k = (v, kind)
            if k not in first_seen or r[3] < first_seen[k][0]: first_seen[k] = (r[3], l)
for (v, kind), (ts, l) in first_seen.items():
    add(v, 'snapshot', kind, ts_date(ts), 'saved by', f'launcher copy {ts[:8]}', l)

# --- Funcom's FTP server: harvest/ftp/cd_patches.txt, the listing of ftp://ftp.funcom.com/cd/patches/ (still online
# in 2026), one patch file per client step with its upload date: "AOPatch_v13.4-v13.5.exe  Dec 20 2001". The date a
# version's earliest patch file was put up is its release (or the day before); later re-uploads (a batch of 15.2.x
# files dated 8 June 2005) are why only the earliest counts, and the order check catches any that still stand out.
# The version a patch starts from existed by then. _EP1/_EP2 are the expansion clients' copies of the same step.
ftp_list = os.path.join(harvest, 'ftp', 'cd_patches.txt')
if os.path.exists(ftp_list):
    first_file = {}
    for l in open(ftp_list, encoding='utf-8', errors='replace'):
        m = re.search(r'(\w{3})\s+(\d{1,2})\s+(\d{4})\s+(\S+)\s*$', l)
        f = re.fullmatch(r'(?:AOPatch_v|AnarchyOnlinePatch)([\d.]+?)(?:_EP\d)?-v?([\d.]+?)(?:_EP\d)?\.exe', m.group(4)) if m else None
        if not f: continue
        d = datetime(int(m.group(3)), MON[m.group(1)[:3].lower()], int(m.group(2))).strftime('%Y-%m-%d')
        for v, role in ((f.group(1), 'from'), (f.group(2), 'to')):
            if (v, role) not in first_file or d < first_file[(v, role)][0]: first_file[(v, role)] = (d, m.group(4))
    # A four-number version (18.3.6.0) is a test build when a three-number file for the same version exists
    # (18.3.5.0-v18.3.6.0 on 31 May 2010, before the live 18.3.5-v18.3.6 on 11 June): it only says "not before".
    three = {norm(v)[0] for (v, role) in first_file if role == 'to' and len(v.split('.')) <= 3}
    for (v, role), (d, name) in first_file.items():
        if role == 'to' and len(v.split('.')) > 3 and norm(v)[0] in three:
            add(v, 'ftp', 'mention', d, 'test thread', f'ftp.funcom.com/cd/patches/{name}', f'{name} (test build)')
        elif role == 'to': add(v, 'ftp', 'mention', d, 'patch file', f'ftp.funcom.com/cd/patches/{name}', name)
        else: add(v, 'ftp', 'mention', d, 'saved by', f'ftp.funcom.com/cd/patches/{name}', f'{name} (patches from it)')

# --- Funcom's patch server, update.anarchy-online.com/patches/ (harvest/ftp/update_server.tsv, from
# patch_server_dates.py): the same files with their own dates, which sometimes keep the original upload where the
# FTP copy was put up again (17.1.1-to-17.1.2: FTP October 2008, this server 14 February 2007). Both count as
# "Funcom's patch file", so the earlier of the two wins.
# The server gives GMT, the FTP listing Funcom's own Oslo time: a file put up at 23:23 GMT (12.2, 13 July 2001) is
# 14 July on the FTP, so the GMT stamp is moved to Oslo time first (CET, CEST from the last Sunday of March to the
# last Sunday of October at 01:00 GMT, the EU rule since 1996), or every late-evening upload would gain a day.
def oslo_day(stamp):
    t = datetime.strptime(stamp[:19], '%Y-%m-%d %H:%M:%S')
    def last_sunday(month):
        d = datetime(t.year, month, 31, 1)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return (t + timedelta(hours=2 if last_sunday(3) <= t < last_sunday(10) else 1)).strftime('%Y-%m-%d')
srv = os.path.join(harvest, 'ftp', 'update_server.tsv')
if os.path.exists(srv):
    first_srv = {}
    for r in rows(srv)[1:]:
        if len(r) < 3 or r[1] != '200' or not r[2]: continue
        f = re.fullmatch(r'(?:AOPatch_v|AnarchyOnlinePatch)([\d.]+?)(?:_EP\d)?-v?([\d.]+?)(?:_EP\d)?\.exe', r[0])
        if not f: continue
        v, d = f.group(2), oslo_day(r[2])
        if len(v.split('.')) > 3 and norm(v)[0] in three: continue        # a test build, as on the FTP
        if v not in first_srv or d < first_srv[v][0]: first_srv[v] = (d, r[0], r[2])
    for v, (d, name, stamp) in first_srv.items():
        add(v, 'patch server', 'mention', d, 'patch file', f'update.anarchy-online.com/patches/{name}', f'{name} ({stamp} GMT)')

# --- 2001 fan sites (harvest/lostnotes/sites2001, from find_lost_notes.py): some copied Funcom's notes word for word,
# as ao.drtwister.com's "AO patches" pages did ("Patch Version: 12.1.2 ... Changes from 12.1.1 to 12.1.2: ..."). A
# "Changes from A to B" heading there is notes for B, dated only by when the page was saved.
fan = os.path.join(harvest, 'lostnotes', 'sites2001')
for r in rows(os.path.join(fan, 'done.tsv')):
    if len(r) < 9 or r[2] != 'ok' or 'html' not in r[4]: continue
    p = os.path.join(fan, 'files', r[8])
    if not os.path.exists(p): continue                      # two pages were quarantined by Windows Defender
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', open(p, encoding='latin-1').read())))
    # (also "Changes from 12.2.05-12.2.06:", as drtwister wrote some)
    for m in re.finditer(r'Changes from (1[12]\.[\d.]*\d)\s*(?:to|-)\s*(1[12]\.[\d.]*\d)', t):
        host = re.sub(r'^https?://([^/:]+).*', r'\1', r[1])
        add(m.group(2), 'fansite', 'notes', ts_date(r[3]), 'saved by', f'{host} ({r[3][:8]})', m.group(0))

# and AO Stratics' news posts that carry Funcom's notes (inventory/fan_notes.json, picked out by hand, 2 Dec 2026)
_fn = os.path.join(out, 'fan_notes.json')
for r in json.load(open(_fn, encoding='utf-8')) if os.path.exists(_fn) else []:
    if r['filed'] == 'named': add(r['version'], 'fansite', 'notes', r['date'], 'listed', r['where'], r['heading'] or r['lines'][0])

# Forum threads that carry the notes themselves: "patch notes", "update notes" or "release notes" in the title, or
# Funcom's Update Notes board, with a first post long enough to be notes (120 words or more). Threads from test or
# "next patch" boards carry preliminary (test) notes, kept apart so they never stand in for the live notes.
NOTES_TITLE = re.compile(r'(patch|update|release|build)\s*(release\s*)?notes|changes text|^update notes$', re.I)
def forum_kind(v, froms, title, board, words, how):
    official = re.fullmatch(r'update notes', board.strip(), re.I)   # Funcom's own board for release notes
    if v in froms: return 'mention'
    if words < (30 if official else 120): return 'thread'
    if NOTES_TITLE.search(title) or re.fullmatch(r'update notes', board.strip(), re.I):
        return 'preliminary' if how == 'test thread' or re.search(r'preliminary|test', title, re.I) else 'notes'
    return 'thread'

# --- the 2001-2003 forum ---
for line in gzip.open(forum_threads, 'rt', encoding='utf-8'):
    t = json.loads(line)
    if t.get('src') == 'prebeta' or not t['posts']: continue
    _, rest = find_date(t['title'])
    vs = list(dict.fromkeys(versions(rest)))
    if not vs: continue
    p = t['posts'][0]
    how = 'test thread' if TEST.search(t['board'] + ' ' + t['title']) else 'first post'
    words = len(html.unescape(re.sub(r'<[^>]+>', ' ', p.get('h', ''))).split())
    froms = range_starts(rest)
    for v in vs:
        add(v, 'forum 2001-03', forum_kind(v, froms, t['title'], t['board'], words, how), p['d'][:10], how,
            f"forum {t['key']} ({t['board']}, {p['a']}, {words} words)", t['title'])

# Funcom's Update Notes board kept one rolling thread per run of releases, renamed after the newest ("17.7.3 Update
# Notes" holds 17.7 on 11 Dec 2007, 17.7.1 on 13 Dec, 17.7.2 on 19 Dec and 17.7.3 on 30 Jan 2008, one post each, the
# days the patch files were put up). So each post that opens with a version dates that version; posts on the thread's
# later pages count too. (A first post can be early notes edited later: 17.1's was posted 23 Jan 2007, then "Updated
# with full release notes" on 8 Feb, its patch file's day; the order check sorts those out.)
POST = re.compile(r'<li class="postbit[^"]*" id="post_(\d+)">(.*?)</li>\s*(?=<li class="postbit|</ol>)', re.S)
def official_posts(tid, sub, r, board):
    pages = [x for x in rows(os.path.join(harvest, sub, 'done.tsv'))
             if len(x) > 8 and x[2] == 'ok' and re.search(rf'showthread\.php\?{tid}(?:-|$|&)', x[1])]
    found, named, last = 0, set(), None
    title_vs = []
    for x in pages:
        s = open(os.path.join(harvest, sub, 'files', x[8]), encoding='utf-8', errors='replace').read()
        tt = re.search(r'<title>(.*?)</title>', s, re.S)
        if tt and not title_vs:
            t = html.unescape(tt.group(1))
            title_vs = [v for v in versions(find_date(t)[1]) if v not in range_starts(t)]
        for pid, p in POST.findall(s):
            dd = re.search(r'class="date"[^>]*>(.*?)</span>', p, re.S)
            b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', p, re.S)
            who = re.search(r'member\.php\?\d+-([^"&]+)"', p)
            if not dd or not b: continue
            d = find_date(html.unescape(re.sub(r'<[^>]+>', ' ', dd.group(1))).replace('\xa0', ' '))[0]
            text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b.group(1)))).strip()
            head = text[:80]
            # from 2013 Funcom's posts open with the patch's own date ("Patch Date: April 21, 2015"), which can be a few
            # days after the post (18.7's notes went up on 19 April for the 21 April patch): that date wins
            pm = re.search(r'patch date\s*:?\s*(.{6,40})', text, re.I)
            pdate = find_date(pm.group(1))[0] if pm else ''
            if d and (not last or d >= last[0]):
                last = (d, pid, who.group(1) if who else '?', len(text.split()), head, pdate)
            vs = [v for v in versions(find_date(head)[1]) if v not in range_starts(head)][:1]
            if not vs or not d: continue
            add(vs[0], 'forum later', 'notes', d, 'notes posted',
                f"thread {tid} post {pid} ({board}, {who.group(1) if who else '?'}, {len(text.split())} words)", head)
            if pdate:
                add(vs[0], 'forum later', 'notes', pdate, 'in the notes',
                    f"thread {tid} post {pid} ({board}, {who.group(1) if who else '?'}): Patch Date", head)
            named.add(norm(vs[0])[0]); found += 1
    # The thread is named after its newest release; when no post names that version, its post is the newest one
    # ("18.4.8 Update Release Notes" opens "New Content: The final Dust Brigade door is now open")
    for v in title_vs[-1:]:
        if norm(v)[0] not in named and last and last[3] >= 30:
            d, pid, who, words, head, pdate = last
            add(v, 'forum later', 'notes', d, 'notes posted',
                f"thread {tid} post {pid} ({board}, {who}, {words} words; the thread's newest post)", head)
            if pdate:
                add(v, 'forum later', 'notes', pdate, 'in the notes',
                    f"thread {tid} post {pid} ({board}, {who}; the thread's newest post): Patch Date", head)
            found += 1
    return found

# --- the later patch forum: harvest/forum and forum_retry, page 1 of each thread ---
seen_threads = set()
for sub in ('forum', 'forum_retry'):
    for r in rows(os.path.join(harvest, sub, 'done.tsv')):
        if len(r) < 9 or r[2] != 'ok' or re.search(r'/page\d+$', r[1]): continue
        m = re.search(r'showthread\.php\?(\d+)', r[1])
        if not m or m.group(1) in seen_threads: continue
        s = open(os.path.join(harvest, sub, 'files', r[8]), encoding='utf-8', errors='replace').read()
        tt = re.search(r'<title>(.*?)</title>', s, re.S)
        dd = re.search(r'class="date"[^>]*>(.*?)</span>', s, re.S)
        if not tt: continue
        seen_threads.add(m.group(1))
        title = html.unescape(tt.group(1)).strip()
        d = ''
        if dd:
            d, _ = find_date(html.unescape(re.sub(r'<[^>]+>', ' ', dd.group(1))).replace('\xa0', ' '))
        who = re.search(r'member\.php\?\d+-([^"&]+)"', s)
        boards = re.findall(r'class="navbit"><a href="forumdisplay\.php\?\d+-[^"]*">([^<]*)</a>', s)   # the breadcrumb
        _, rest = find_date(title)
        board = html.unescape(boards[-1]) if boards else '?'
        how = 'test thread' if TEST.search(board + ' ' + title) else 'first post'
        first = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', s, re.S)
        words = len(html.unescape(re.sub(r'<[^>]+>', ' ', first.group(1))).split()) if first else 0
        froms = range_starts(rest)
        official = re.fullmatch(r'update notes', board.strip(), re.I)
        if official and official_posts(m.group(1), sub, r, board): continue   # dated post by post instead
        for v in dict.fromkeys(versions(rest)):
            kind = forum_kind(v, froms, title, board, words, how)
            add(v, 'forum later', kind, d, how,
                f"thread {m.group(1)} ({board}, {who.group(1) if who else '?'}, {words} words)", title)

# Dates written without a year ("Changes December 20th:" in the 13.4 series) take the year of the version's own
# earliest other date (the first forum thread or saved page naming it)
def year_for(v):
    ds = [e[5] for e in evidence if e[0] == v and e[5] and not e[5].startswith('????')]
    return min(ds)[:4] if ds else ''
for i, e in enumerate(evidence):
    if e[5].startswith('????'):
        y = year_for(e[0])
        evidence[i] = e[:5] + ((y + e[5][4:]) if y else '',) + e[6:]
for i, x in enumerate(notesets):
    if x[4].startswith('????'):
        y = year_for(norm(x[3])[0]) if x[3] else ''
        notesets[i] = x[:4] + ((y + x[4][4:]) if y else '',)

def vkey(v): return [int(x) for x in v.split('.')]
with open(os.path.join(out, 'evidence.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tbuild\tas written\tsource\tkind\tdate\tdate how\twhere\ttext\n')
    for e in sorted(evidence, key=lambda e: (vkey(e[0]), e[5] or '9999')): f.write('\t'.join(e) + '\n')

# --- one line per version ---
byv = collections.defaultdict(list)
for e in evidence: byv[e[0]].append(e)
RANK = {'in the notes': 0, 'notes posted': 0.5, 'patch file': 1, 'listed': 1, 'named with date': 2, 'first post': 3, 'saved by': 4, 'test thread': 5}
def best(es):
    # A grey news date is a release date only when nothing else shows the version more than 45 days earlier:
    # Funcom put old notes up again (all of 13.2-17.3 in June 2007, and later compilations such as 18.4's in 2011).
    other = min((e[5] for e in es if e[5] and e[3] != 'grey' and e[6] in ('in the notes', 'first post', 'saved by',
                                                                            'named with date', 'dated update')), default='')
    def republished(e):
        if e[6] != 'listed' or not other: return False
        return (datetime.strptime(e[5], '%Y-%m-%d') - datetime.strptime(other, '%Y-%m-%d')).days > 45
    # previews and preliminary notes come before the release ("17.8 Preview", December 2007; 17.8 came out March 2008)
    dated = [e for e in es if e[5] and e[6] in RANK and not republished(e) and e[4] not in ('preview', 'preliminary')]
    if not dated: return ('', '', '')
    e = min(dated, key=lambda e: (RANK.get(e[6], 9), e[5]))
    return e[5], f'{e[3]}, {e[6]}', e[7]
vrows = []
for v in sorted(byv, key=vkey):
    es = byv[v]
    live = sorted({e[3] for e in es if e[4] == 'notes'})
    notes = live + sorted({f'{e[3]} (preliminary)' for e in es if e[4] in ('preliminary', 'preview') and e[3] not in live})
    d, how, where = best(es)
    in_notes = sorted({e[5] for e in es if e[6] in ('in the notes', 'dated update')})
    forum = min((e[5] for e in es if e[3].startswith('forum') and e[5]), default='')
    saved = min((e[5] for e in es if e[6] == 'saved by'), default='')
    test = min((e[5] for e in es if e[6] == 'test thread' and e[5]), default='')
    builds = sorted({e[1] for e in es if e[1]}, key=int)
    counts = ', '.join(f'{k} {n}' for k, n in collections.Counter(e[3] for e in es).items())
    series = '.'.join(v.split('.')[:2])
    flag = ('forum titles only' if all(e[3].startswith('forum') for e in es) else
            'no notes found' if not live else '')
    if flag == 'forum titles only' and not any(not x[3].startswith('forum') for x in evidence
                                                if '.'.join(x[0].split('.')[:2]) == series):
        flag = 'forum titles only; series unknown elsewhere, may not be a version'
    vrows.append(dict(v=v, series=series, notes=notes, d=d, how=how.split(', ')[-1], fullhow=how, where=where,
                      in_notes=in_notes, forum=forum, saved=saved, test=test, builds=builds, counts=counts,
                      flag=flag, es=es, lo='', hi='', order=''))

# --- the owner's decisions, version by version: OUT/decisions.tsv (version, decision, note), kept by hand ---
# (version, decision, note, date): a date there overrides the sources' best date ("decided", e.g. a re-uploaded
# patch file's date replaced by the list it matches)
decisions = {r[0]: (r + [''])[1:4] for r in rows(os.path.join(out, 'decisions.tsv'))[1:] if len(r) >= 3}
# a live version no source names on its own, known only because the next one's notes start from it ("Changes from
# 11.5.1 to 11.5.2"): listed from its decision (owner, 5 Dec 2026: "if it's a patch version it needs its own row")
for v, (dec, _, _) in decisions.items():
    if v not in byv and dec.startswith('keep: known from the next notes'):
        vrows.append(dict(v=v, series='.'.join(v.split('.')[:2]), notes=[], d='', how='', fullhow='', where='', in_notes=[],
                          forum='', saved='', test='', builds=[], counts='', flag='', es=[], lo='', hi='', order=''))
vrows.sort(key=lambda r: vkey(r['v']))
for r in vrows:
    r['decision'], r['dnote'], dd = decisions.get(r['v'], ('', '', ''))
    if dd.startswith('<'):    # "<2001-06-11": only a bound is known (11.0 came before 11.1)
        r['d'], r['how'], r['fullhow'], r['where'] = dd[1:], 'saved by', 'decisions.tsv, on or before', 'decisions.tsv'
    elif dd == 'unknown':     # no date is known (12.0: owner, 1 Dec 2026)
        r['d'], r['how'], r['fullhow'], r['where'] = '', 'unknown', 'decisions.tsv, unknown', 'decisions.tsv'
    elif dd: r['d'], r['how'], r['fullhow'], r['where'] = dd, 'decided', 'decisions.tsv, decided', 'decisions.tsv'

# --- the order of versions: each came out after the one before it and before the one after it ---
# Versions with a dated release ("anchors") should have dates that never go down as the numbers go up. The heaviest
# such chain (exact dates weigh more than close ones) is taken as right; an anchor outside it is "out of order".
# Every version then gets a window: after the last chained anchor before it and before the first one after it,
# narrowed by its own "saved by" (no later than) and test-thread (no earlier than) dates. Left out: versions that
# may not be real (flagged), and the early two-digit numbers (11.15.1, 12.52.1) whose place in the order is unclear.
WEIGHT = {'decided': 4, 'notes posted': 3, 'in the notes': 3, 'patch file': 3, 'listed': 3, 'named with date': 2, 'first post': 1}
def orderable(r):
    p = [int(x) for x in r['v'].split('.')]
    return not r['flag'] and not (p[0] < 17 and p[1] >= 10)
seq = [r for r in vrows if orderable(r)]
anchors = [r for r in seq if r['how'] in WEIGHT]
total, back = [0] * len(anchors), [-1] * len(anchors)
for i, a in enumerate(anchors):
    total[i] = WEIGHT[a['how']]
    for j in range(i):
        if anchors[j]['d'] <= a['d'] and total[j] + WEIGHT[a['how']] > total[i]:
            total[i], back[i] = total[j] + WEIGHT[a['how']], j
chain = set()
i = max(range(len(anchors)), key=lambda i: total[i]) if anchors else -1
while i != -1: chain.add(anchors[i]['v']); i = back[i]
for a in anchors:
    if a['v'] not in chain: a['order'] = 'out of order'
chained = [x for x in seq if x['v'] in chain]
for r in vrows:                       # every version gets a window, the flagged ones too (they may still be real)
    if r['v'] in chain:
        r['lo'] = r['hi'] = r['d']; continue
    lo = max((x['d'] for x in chained if vkey(x['v']) < vkey(r['v'])), default='')
    hi = min((x['d'] for x in chained if vkey(x['v']) > vkey(r['v'])), default='')
    # (test-board threads are no "not before": "13.5 vs 13.4" was posted in Next patch after 13.5 was live)
    if r['saved'] and (not hi or r['saved'] < hi): hi = r['saved']
    r['lo'], r['hi'] = lo, hi
    if lo and hi and lo > hi: r['order'] = (r['order'] + '; ' if r['order'] else '') + 'window closes (its bounds disagree)'
    elif r['order'] == 'out of order' and r['d'] and lo and hi and not (lo <= r['d'] <= hi):
        r['order'] = f"out of order: its date {r['d']} is outside {lo} .. {hi}"

# --- notes filed under a date: match the launcher's dated lists to versions that have no notes of their own ---
# A version came out after the last dated release before it ("not before", from the order above) and no later than
# the first sign of it existing: a saved page or download list naming it, or a forum thread about it on the live
# servers ("not after"). The launcher's lists headed only by a date ("Changes 20.03.02", "Update Thursday October
# 2nd 2003") are matched to such versions keeping both in order, as many as fit; server-side-only updates are left
# out, since they changed no client version. A match is "probably" when only one list fits the version's window,
# "possibly" (with the other candidates named) when several do. Versions decided as markers, skips or drops are left out.
SKIP_DECIDED = re.compile(r'beta start|release$|skipped|drop|test build')
lists = []
for n, title, head, v, d in notesets:
    if not d or versions(find_date(head)[1]) or re.search(r'server\s*side', head, re.I): continue
    lists.append(dict(n=n, title=title, head=head, d=d))
for d, (path, head) in funcom_lists.items():          # Funcom's own lists, where the launcher has none that day
    if not any(x['d'] == d for x in lists):
        lists.append(dict(n=path, title="Funcom's site", head=head, d=d))
lists.sort(key=lambda x: x['d'])
for r in vrows:
    r['match'], r['match_q'] = '', ''
    first_live = min((e[5] for e in r['es'] if e[5] and e[4] != 'mention' and e[6] in ('first post', 'saved by')), default='')
    saved_any = min((e[5] for e in r['es'] if e[5] and e[6] == 'saved by'), default='')   # download lists count too
    r['mhi'] = min([x for x in (r['hi'], first_live, saved_any) if x], default='')
targets = [r for r in vrows if 'no notes found' in r['flag'] and not SKIP_DECIDED.search(r['decision'])]
targets += [r for r in vrows if r['decision'].startswith('keep: notes') and r not in targets]
targets.sort(key=lambda r: vkey(r['v']))
# The saved patch lists narrow it further: a version came out after the last saved list that has neither it nor any
# later version (less two weeks, in case a list was updated late), and no later than the first list that has it.
def dl_window(v):
    k = vkey(v)
    def newest(vs): return max((vkey(x) for x in vs if re.fullmatch(r'[\d.]+', x)), default=[0])
    hi = min((d for d, vs in dlists if newest(vs) >= k), default='')
    lo = max((d for d, vs in dlists if newest(vs) < k and (not hi or d < hi)), default='')
    if lo: lo = (datetime.strptime(lo, '%Y-%m-%d') - timedelta(days=14)).strftime('%Y-%m-%d')
    return lo, hi
for r in targets:
    dlo, dhi = dl_window(r['v'])
    r['mlo'] = max(x for x in (r['lo'], dlo) if x) if (r['lo'] or dlo) else ''
    r['mhi'] = min(x for x in (r['mhi'], dhi) if x) if (r['mhi'] or dhi) else ''
    pf = min((e[5] for e in r['es'] if e[6] == 'patch file'), default='')
    if pf:                                        # Funcom's patch file: notes from 2 days before to 3 days after it
        p = datetime.strptime(pf, '%Y-%m-%d')
        r['mlo'] = (p - timedelta(days=3)).strftime('%Y-%m-%d')   # (the window is "after mlo", so 3 = 2 days before)
        r['mhi'] = (p + timedelta(days=3)).strftime('%Y-%m-%d')
    r['lo'], r['hi'] = r['mlo'], r['mhi']        # the narrower window is the one shown
def fits(r, L): return (not r['mlo'] or L['d'] > r['mlo']) and (not r['mhi'] or L['d'] <= r['mhi'])
# As many matches as fit, and among those the lists nearest each version's patch-file date
def pfd(r): return min((e[5] for e in r['es'] if e[6] == 'patch file'), default='')
def days(a, b): return abs((datetime.strptime(a, '%Y-%m-%d') - datetime.strptime(b, '%Y-%m-%d')).days)
def gain(r, L): return 1000 - (min(days(L['d'], pfd(r)), 500) if pfd(r) else 250)
m, k = len(targets), len(lists)
best_n = [[0] * (k + 1) for _ in range(m + 1)]
for i in range(m - 1, -1, -1):
    for j in range(k - 1, -1, -1):
        best_n[i][j] = max(best_n[i + 1][j], best_n[i][j + 1],
                           gain(targets[i], lists[j]) + best_n[i + 1][j + 1] if fits(targets[i], lists[j]) else 0)
i = j = 0
while i < m and j < k:
    if fits(targets[i], lists[j]) and best_n[i][j] == gain(targets[i], lists[j]) + best_n[i + 1][j + 1]:
        r, L = targets[i], lists[j]
        alts = [x for x in lists if fits(r, x) and x is not L]
        # "probably": the only list that fits, or the one on (or a day either side of) the patch file's date
        near = [x for x in lists if fits(r, x) and pfd(r) and days(x['d'], pfd(r)) <= 1]
        same = [x for x in near if days(x['d'], pfd(r)) == 0]
        r['match_q'] = ('probably' if not alts or (L in near and len(near) == 1) or (same == [L]) else 'possibly')
        r["match"] = ((f"launcher {L['n']}" if isinstance(L["n"], int) else str(L["n"])) + f" ({L['title']}): {L['head']}" +
                      (f"; other lists that fit: {', '.join(x['head'] for x in alts[:4])}" if alts else ''))
        i += 1; j += 1
    elif best_n[i][j] == best_n[i + 1][j]: i += 1
    else: j += 1
print(sum(1 for r in vrows if r['match']), 'of', m, 'versions without notes matched to a dated launcher list',
      f"({sum(1 for r in vrows if r['match_q'] == 'probably')} probably)")

with open(os.path.join(out, 'versions.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tseries\tnotes in\tbest date\tdate from\twhere\tdates in the notes\tearliest forum thread\t'
            'earliest saved\tbuilds\tsources\tcheck\tnot before\tnot after\torder check\tdated list\tdated list match\n')
    for r in vrows:
        f.write('\t'.join([r['v'], r['series'], ', '.join(r['notes']), r['d'], r['fullhow'], r['where'],
                           ' '.join(r['in_notes']), r['forum'], r['saved'], ' '.join(r['builds']), r['counts'],
                           r['flag'], r['lo'], r['hi'], r['order'], r['match'], r['match_q']]) + '\n')

# --- a page to read it by: OUT/index.html ---
HOW = {'in the notes': ('exact', 'stated in the notes'), 'listed': ('exact', "Funcom's news date"),
       'patch file': ('exact', "Funcom's patch file"),
       'decided': ('exact', 'decided (see the note)'),
       'notes posted': ('exact', "Funcom's Update Notes post"),
       'named with date': ('good', "dated on Funcom's site"), 'first post': ('good', 'first forum thread'),
       'saved by': ('bound', 'no later than (saved)'), 'test thread': ('bound', 'no earlier than (test thread)'),
       'unknown': ('none', 'no date known (see the note)'), '': ('none', 'no date')}
def esc(s): return html.escape(str(s))
series_rows = collections.OrderedDict()
for r in vrows: series_rows.setdefault(r['series'], []).append(r)
tally = collections.Counter(HOW[r['how']][0] for r in vrows)
parts = [f'''<!doctype html><meta charset="utf-8"><title>Patch inventory</title>
<style>
:root{{--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#e3e3e3;--exact:#1d7a3a;--good:#2f6db5;--bound:#b07a00;--none:#b3261e;--head:#f4f4f2}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161616;--fg:#e8e8e8;--mute:#9a9a9a;--line:#2e2e2e;--exact:#5cc77f;--good:#7fb0ef;--bound:#e0b040;--none:#f08070;--head:#202020}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif;margin:24px auto;max-width:1200px;padding:0 16px}}
h1{{font-size:22px;margin:0 0 4px}} p{{color:var(--mute);margin:4px 0 14px}}
table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid var(--line);padding:4px 8px;text-align:left;vertical-align:top}}
tr.s td{{background:var(--head);font-weight:600;padding-top:10px}}
.q{{font-size:12px;font-weight:600}} .exact{{color:var(--exact)}} .good{{color:var(--good)}} .bound{{color:var(--bound)}} .none{{color:var(--none)}}
.m{{color:var(--mute);font-size:12px}} details{{font-size:12px;color:var(--mute)}} .flag{{color:var(--none);font-size:12px}}
.legend span{{margin-right:14px}} .win{{font-size:12px}} .dec{{font-size:12px;font-weight:600;color:var(--good)}}
</style>
<h1>Patch inventory</h1>
<p>{len(vrows)} versions from 11.0 to 18.8 across the harvested sources. Dates:
<span class="exact">{tally['exact']} exact</span>, <span class="good">{tally['good']} close</span>,
<span class="bound">{tally['bound']} bounds only</span>, <span class="none">{tally['none']} none</span>.
Build numbers (a fourth number) are folded into their version.
{sum(1 for r in vrows if r['order'].startswith('out of order'))} dates are out of order with their neighbours (shown in red);
versions without an exact or close date show the window their neighbours leave them.</p>
<p class="legend"><span class="exact">exact</span> the notes or Funcom's news list give the day
<span class="good">close</span> dated on Funcom's site, or the first forum thread about it (usually the day it went live)
<span class="bound">bound</span> only "saved by" (no later than) or a test-server thread (no earlier than)</p>
<table><tr><th>Version</th><th>Notes in</th><th>Date</th><th>From</th><th>Other dates</th></tr>''']
for s, rs in series_rows.items():
    parts.append(f'<tr class="s"><td colspan="5">{esc(s)}</td></tr>')
    for r in rs:
        q, label = HOW[r['how']]
        other = []
        if r['in_notes'] and r['how'] != 'in the notes': other.append('in notes ' + ' '.join(r['in_notes']))
        if r['forum'] and r['forum'] != r['d']: other.append('forum ' + r['forum'])
        if r['saved'] and r['saved'] != r['d']: other.append('saved ' + r['saved'])
        ev = ''.join(f'<div>{esc(e[5])} {esc(e[3])} ({esc(e[6])}): {esc(e[7])}: {esc(e[8])}</div>'
                     for e in sorted(r['es'], key=lambda e: e[5] or '9999')[:12])
        window = ''
        if r['lo'] != r['hi'] or not r['lo']:
            if r['lo'] or r['hi']:
                days = ''
                if r['lo'] and r['hi'] and r['lo'] <= r['hi']:
                    n = (datetime.strptime(r['hi'], '%Y-%m-%d') - datetime.strptime(r['lo'], '%Y-%m-%d')).days
                    days = f' ({n} days)'
                window = (f'<div class="win">between {esc(r["lo"] or "?")} and {esc(r["hi"] or "?")}{days}</div>')
        order = f'<div class="flag">{esc(r["order"])}</div>' if r['order'] else ''
        parts.append(f'''<tr><td><b>{esc(r['v'])}</b>{'<div class="m">builds ' + esc(' '.join(r['builds'])) + '</div>' if r['builds'] else ''}
{'<div class="flag">' + esc(r['flag']) + '</div>' if r['flag'] and not r['decision'] else ''}
{'<div class="dec" title="' + esc(r['dnote']) + '">decided: ' + esc(r['decision']) + '</div><div class="m">' + esc(r['dnote']) + '</div>' if r['decision'] else ''}</td>
<td>{esc(', '.join(r['notes'])) or ('' if r['match'] else '<span class="none">none found</span>')}
{'<div class="q ' + ('good' if r['match_q'] == 'probably' else 'bound') + '">' + esc(r['match_q']) + ' a dated launcher list</div><div class="m">' + esc(r['match']) + '</div>' if r['match'] else ''}</td>
<td>{esc(r['d'])}<div class="q {q}">{esc(label)}</div>{window}{order}</td><td class="m">{esc(r['where'])}</td>
<td class="m">{esc('; '.join(other))}<details><summary>{len(r['es'])} sources</summary>{ev}</details></td></tr>''')
parts.append('</table>')
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write('\n'.join(parts))
with open(os.path.join(out, 'launcher.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('series\tseries title\theading\tversion\tdate in the notes\n')
    for x in notesets: f.write('\t'.join(map(str, x)) + '\n')
print(len(notesets), 'launcher note sets,', sum(1 for x in notesets if x[4]), 'dated in their own text')
print(len(evidence), 'pieces of evidence for', len(byv), 'versions')
print('by source:', dict(collections.Counter(e[3] for e in evidence)))
print('launcher series naming no version:', unversioned)

