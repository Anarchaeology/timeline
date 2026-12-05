# Pulls each version's patch notes out of the harvested pages: one file per version, with the notes text, every place
# it was found, and copies that say the same thing merged into one.
#   python -I extract_notes.py HARVEST FORUM_THREADS OUT
# HARVEST is anarchaeology-patch-notes/harvest (with inventory/versions.tsv and decisions.tsv already built);
# FORUM_THREADS is ao_forum_harvest/threads.jsonl.gz; OUT gets:
#   versions/<version>.json  {version, date, date_from, decision, note, notes: [{heading, date, text, sources}]}
#   versions/<version>.md    the same, to read
#   summary.tsv              one line per version: how many sets of notes, from where, how long; and where this and
#                            the inventory disagree on whether there are notes at all
#   index.html               every version's notes on one page, to read through
# The text keeps the notes' own structure in plain Markdown: "**bold**" lines (the notes' headings) and "- " lists,
# indented two spaces per level. Only notes for the live servers are taken: preliminary and test-server notes, previews
# and plans are left out (owner, 29 Nov: test notes would pollute the log).
#
# Sources, best first (where two say the same thing, the better one's text is kept and both are listed):
#   launcher   harvest/launcher/N.html, the live launcher's 51 update series
#   funcom     Funcom's site 2001-2007 (harvest/done.tsv): .../inproduction/live/ and its old/ pages, and the 2001
#              /community/messages/patch.html; only the page's content area, not its menus
#   forum      Funcom's posts on its own forums: the Update Notes board 2007-2015 (harvest/forum, forum_retry), notes
#              threads Funcom staff opened elsewhere on that forum, forums.funcom.com's Patch Notes category
#              2018-2020, and the threads decisions.tsv names ("keep: notes from the forum")
#   grey       Funcom's site 2007-2015 (harvest/later): the release-notes articles
#   snapshot   later saved copies of the launcher (harvest/later/pages, "launcher patches")
#   fansite    2001 fan sites' copies of Funcom's notes (harvest/lostnotes/sites2001; harvest/inventory/fan_notes.json)
#   discord    Funcom's posts in its Discord server 2018-2021, copied by hand by the owner (harvest/discord/patch_notes.tsv):
#              most carry no version number, so each row names the version its date matches
import sys, os, re, gzip, json, html, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # (python -I leaves the script folder out)
from aover import *

harvest, forum_threads, out = sys.argv[1:4]
os.makedirs(os.path.join(out, 'versions'), exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
# Pages that are UTF-8 with a few Windows-1252 bytes pasted in (curly quotes in an 18.6.5 forum post): those
# bytes are read as Windows-1252 rather than lost
import codecs
codecs.register_error('cp1252', lambda e: (e.object[e.start:e.end].decode('cp1252', 'replace'), e.end))
# and the old pages are Windows-1252, not Latin-1 (curly quotes, "\x93Trade Canceled\x94"); the five bytes it leaves
# undefined are read as Latin-1
codecs.register_error('latin1', lambda e: (e.object[e.start:e.end].decode('latin-1'), e.end))
RANK = {'launcher': 0, 'funcom': 1, 'forum': 2, 'grey': 3, 'snapshot': 4, 'fansite': 5, 'discord': 6}

# --- HTML to lines of light Markdown ---
TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?>|<!--.*?-->', re.S)
def md_lines(fragment):
    fragment = re.sub(r'(?is)<(script|style|select|form|noscript)\b.*?</\1>', '', fragment)
    out_, depth, pos = [], 0, 0
    for m in TAG.finditer(fragment):
        out_.append(fragment[pos:m.start()].replace('\n', ' '))
        pos = m.end()
        if not m.group(2): continue
        close, tag = m.group(1), m.group(2).lower()
        if tag in ('ul', 'ol'):
            depth = max(0, depth + (-1 if close else 1)); out_.append('\n')
        elif tag == 'li' and not close: out_.append('\n' + '  ' * max(0, depth - 1) + '\x01')
        elif tag in ('b', 'strong'): out_.append('**')
        elif tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'): out_.append('\n**' if not close else '**\n')
        elif tag in ('br', 'p', 'div', 'tr', 'table', 'blockquote', 'hr', 'dd', 'dt'): out_.append('\n')
        elif tag == 'td': out_.append(' ')
        elif tag == 'img': out_.append(' ')
    out_.append(fragment[pos:])
    text = html.unescape(''.join(out_)).replace('\xa0', ' ').replace('\r', '')
    # a heading run into the line before it ("Fixed a crash when zoning in Car shape. Changes from 12.61-12.62")
    text = re.sub(r'(?<=[.!)])[ \t]+(?=(?:\*\*)?(?:Changes from|Build Notes v)\s*1[1-8]\.)', '\n', text)
    lines = []
    for l in text.split('\n'):
        indent = len(l) - len(l.lstrip(' ')) if '\x01' in l else 0
        l = re.sub(r'[ \t]+', ' ', l).strip()
        l = re.sub(r'\*\*\s*\*\*', '', l)                       # empty bold
        l = re.sub(r'\*\*\s+', '**', l); l = re.sub(r'\s+\*\*(?=\s|$)', '**', l)
        if l.startswith('\x01'): l = ' ' * indent + '- ' + l[1:].strip()
        l = l.replace('\x01', '')
        if re.fullmatch(r'[\s*\-_=]*', l): continue             # blank, "====", "**"
        lines.append(l.rstrip())
    return lines

# ("Patch Notes v.14.7.10": the dot after the v hides the version)
def plain(l): return re.sub(r'\bv\.\s*(?=1[1-8]\.)', 'v', l.replace('*', '')).strip(' -:\t')
# The pages' own boilerplate, not notes: "Build Notes for items that have passed the test process and have been
# patched to the live servers.", "Release notes for the 17.5 Update", the old site's "Archive" and "Latest Patch"
BOILER = re.compile(r'^(?:preliminary [\d.]+ update notes|build notes for items that have passed the test process.*|release notes for (?:the )?[\d.]+(?: update| series)?\.?|'
                    r'these are the release notes for the [\d.]+ update.*|archive|latest patch|on live server|previous patches|'
                    r'previous updates|.*last updates shown on top\.?|'
                    # pointers to notes elsewhere ("The 17.6 Release Notes have been updated ... You'll find those here.")
                    r'the [\d.]+ release notes have been updated.*|you.ll find (?:those|that|them) here\.?|'
                    r'the release notes for the [\d.]+ update\.?|you can click here to .*|back)$', re.I)
# A forum post's signature: a staff name alone on the last line
SIGNATURE = re.compile(r'^[-~\s]*(?:cz|silirrion|means|genele|tarib|pharamond|kintaii|michizure|andyb|famine|ensane|craig|'
                       r'morgan|gaute|vhab|lindelu|flaptoot|mstrbstrd|macrosun|anarrina|cosmik|waldgeyst)[\s.!]*$', re.I)
def is_list(l): return l.lstrip().startswith('- ')

# --- cutting a page into sets of notes ---
# A heading starts a set: a short line (bold, or 60 characters or fewer) that heading matches and that names a
# version or a date. Range starts ("Changes from 13.1 to 13.2") are left out: the notes belong to the range's end.
def head_of(l):
    if is_list(l): return None
    p = plain(l)
    if not p or len(p) > 100 or (len(p) > 60 and '**' not in l): return None
    if not heading.match(p) and not re.match(r'(?:(?:patch )?version\s*:?\s*)?v?1[1-8]\.\d[\d.]*\b', p, re.I): return None
    d, rest = find_date(p)
    froms = range_starts(rest)
    vs = [v for v in versions(rest) if v not in froms]
    if not vs and not d:
        y = NO_YEAR.search(p) if re.match(r'\W*(changes|update)', p, re.I) else None   # "Changes December 20th:"
        if not y: return None
        return {'v': '', 'vs': [], 'd': '', 'head': p}
    # "18.3.9/18.3.10 Update Release Notes": one set of notes for both
    return {'v': vs[-1] if vs else '', 'vs': list(dict.fromkeys(vs)), 'd': d, 'head': p}

def cut(lines, page_v):
    """[(v or '', date, heading, lines)]: text before the first heading belongs to the page's version."""
    sets, cur = [], {'v': page_v, 'vs': [page_v] if page_v else [], 'd': '', 'head': '', 'lines': []}
    for i, l in enumerate(lines):
        h = head_of(l)
        if h:
            # a date alone right above "Version 15.3.2": one heading
            if not h['v'] and h['d'] and i + 1 < len(lines):
                nxt = head_of(lines[i + 1])
                if nxt and nxt['v'] and not nxt['d'] and not re.sub(r'[\W_]+|\b(?:client|side|update)\b', '', find_date(h['head'])[1], flags=re.I):
                    lines[i + 1] = '**' + h['head'] + ': ' + plain(lines[i + 1]) + '**'
                    continue
            sets.append(cur)
            cur = dict(h, lines=[])
        elif not BOILER.match(plain(l)): cur['lines'].append(l)
    sets.append(cur)
    # a set with no real text is a menu entry or an empty heading
    # ("Performed backend/database work." is all 18.8.33's notes say); an index of discussion threads is no notes
    def index(s): return sum(1 for l in s['lines'] if re.search(r'discussion thread', l, re.I)) * 2 > len(s['lines'])
    # and a lone page title ("**Shadowlands tweaking III**") is none either
    def title_only(s): return all(l.startswith('**') for l in s['lines']) and sum(len(plain(l).split()) for l in s['lines']) < 8
    return [s for s in sets if sum(len(plain(l).split()) for l in s['lines']) >= 3 and (s['v'] or s['d'] or s['head'])
            and not index(s) and not title_only(s)]

# --- the sources ---
docs = []          # (source, where, date, page_v, lines, series_v)
URL = {}           # where -> a link a reader can follow: the Wayback Machine's copy, or the live page
def wb(ts, url): return f'https://web.archive.org/web/{ts}/{url}'
def add_doc(source, where, date, page_v, lines, series_v='', url=''):
    if url: URL[where] = url
    # a dated update no version claims is filed under its series' first version (14.8 for the 14_8_2.html page,
    # whose dated lists are the same as the launcher's Upgrade: Missions page)
    docs.append((source, where, date, page_v, lines, series_v or series_of(norm(page_v)[0] if page_v else '')))

def rows(path):
    return [l.rstrip('\n').split('\t') for l in open(path, encoding='utf-8')] if os.path.exists(path) else []
decisions = {r[0]: (r + ['', '', ''])[1:4] for r in rows(os.path.join(harvest, 'inventory', 'decisions.tsv'))[1:] if r}
def series_of(v): return '.'.join(v.split('.')[:2]) if v else ''

# Launcher pages naming no version: the series they are (grey articles "Version 14.8 (Upgrade: Missions) Release
# Notes", "Version 15.0 (Upgrade: Shadowlands)"; 16-18 are the 15.0, 15.1 and 15.2 runs)
SERIES_PAGE = {13: '14.8', 14: '14.9', 15: '15.0', 16: '15.0', 17: '15.1', 18: '15.2'}
for n in range(1, 52):
    p = os.path.join(harvest, 'launcher', f'{n}.html')
    if not os.path.exists(p): continue
    s = open(p, encoding='utf-8', errors='cp1252').read()
    title = html.unescape(re.search(r'<h3>(.*?)</h3>', s, re.S).group(1)).strip()
    body = s[s.find('<h3>'):]
    page_v = SERIES_PAGE.get(n) or (versions(title) or [''])[0]
    add_doc('launcher', f'launcher {n}', '', page_v if n in SERIES_PAGE else '', md_lines(body), series_of(norm(page_v)[0]) if page_v else '',
            url=f'http://launcher.anarchy-online.com/patches?patch_id={n}')

def content_area(s, marker):
    i = s.find(marker)
    if i < 0: return ''
    c = s[s.find('>', i) + 1:]                       # after the opening tag
    # (2003-04 pages put their "Previous Updates" list after the notes, in <div id="barWrap">)
    ends = [c.find(e) for e in ('<!-- /centerLeft', '<div id="right"', '<div id="footer"', '<td id="rightBar"', '<div id="barWrap"')
            if c.find(e) > 0]
    return c[:min(ends)] if ends else c

# (the 2003-07 site's last line: "Rules of Conduct - About us - Contact - Partners - Licenses - Live Team - ...")
FOOT = re.compile(r'©|copyright|all rights reserved|funcom oslo|privacy policy|terms of use|^top$|back to top|'
                  r'^rules of conduct\b|^top of page$', re.I)
def unfoot(lines):
    while lines and (FOOT.search(lines[-1]) or len(lines[-1]) < 3): lines.pop()
    return lines

for r in rows(os.path.join(harvest, 'done.tsv')):
    if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
    url = html.unescape(r[1]); path = re.sub(r'^https?://[^/]+', '', url)
    if not re.search(r'/inproduction/live|/messages/patch\.html', path): continue
    s = open(os.path.join(harvest, 'files', r[8]), encoding='cp1252', errors='latin1').read()
    frag = content_area(s, 'id="content"') if 'id="content"' in s else s[s.lower().find('<body'):]
    m = re.search(r'/old/(\d+(?:_\d+)*)(?:_x)?\.html', path)
    page_v = m.group(1).replace('_', '.') if m and m.group(1)[:2] in ('11', '12', '13', '14', '15', '16', '17') else ''
    add_doc('funcom', f'funcom {path} ({r[3][:8]})', ts_date(r[3]), page_v, unfoot(md_lines(frag)), url=wb(r[3], url))

# grey articles
listed = {}
grey = []
for sub in ('pages', 'articles'):
    for r in rows(os.path.join(harvest, 'later', sub, 'done.tsv')):
        if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
        grey.append((sub, r))
        if 'frontend.cgi' in r[1]:
            s = open(os.path.join(harvest, 'later', sub, 'files', r[8]), encoding='cp1252', errors='latin1').read()
            for y, md, fid in re.findall(r'<span class="date">(\d{4})\.(\d\d\.\d\d)</span>\s*<br\s*/?>\s*<a href="[^"]*func_id=(\d+)', s):
                listed.setdefault(fid, f'{y}-{md.replace(".", "-")}')
seen_articles = set()
NOT_LIVE = re.compile(r'preview|preliminary|plans|test ?live|test ?server|coming soon', re.I)
for sub, r in grey:
    m = re.search(r'publish\.show.*?func_id=(\d+)', html.unescape(r[1]))
    if not m or m.group(1) in seen_articles: continue
    s = open(os.path.join(harvest, 'later', sub, 'files', r[8]), encoding='cp1252', errors='latin1').read()
    t = re.search(r'<div class="content">\s*(?:<p>)?\s*<h1>(.*?)</h1>', s, re.S)
    if not t: continue
    seen_articles.add(m.group(1))
    title = html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip()
    if not re.search(r'notes|update', title, re.I) or NOT_LIVE.search(title) or not versions(title): continue
    fid = m.group(1)
    lines = unfoot(md_lines(content_area(s, '<div class="content">')))
    if lines and plain(lines[0]) == title: lines = lines[1:]
    add_doc('grey', f'grey article {fid}: {title}', listed.get(fid, ts_date(r[3])), versions(title)[0], lines, url=wb(r[3], html.unescape(r[1])))

# later copies of the launcher
for sub, r in grey:
    if sub != 'pages' or not r[9].startswith('launcher patches') or '/exepatch' in r[1]: continue
    s = open(os.path.join(harvest, 'later', 'pages', 'files', r[8]), encoding='utf-8', errors='cp1252').read()
    if '<h3>' not in s: continue
    title = html.unescape(re.search(r'<h3>(.*?)</h3>', s, re.S).group(1)).strip()
    pid = re.search(r'patch_id=(\d+)', r[1])
    n = int(pid.group(1)) if pid else 0
    page_v = SERIES_PAGE.get(n) or (versions(title) or [''])[0]
    add_doc('snapshot', f'launcher copy {r[3][:8]}' + (f' (patch_id={n})' if n else ''), ts_date(r[3]),
            page_v if n in SERIES_PAGE else '', md_lines(s[s.find('<h3>'):]), series_of(norm(page_v)[0]) if page_v else '',
            url=wb(r[3], html.unescape(r[1])))

# Funcom's forum, 2004-2015: the Update Notes board post by post, and notes threads Funcom staff opened elsewhere
STAFF = {'cz', 'silirrion', 'means', 'genele', 'tarib', 'pharamond', 'kintaii', 'michizure', 'andyb', 'famine', 'ensane',
         'craig', 'morgan', 'gaute', 'vhab', 'lindelu', 'flaptoot', 'mstrbstrd', 'macrosun', 'anarrina',
         'cosmik'}     # (Cosmik's user title on the 2001-03 forum: "Community", once "Funcom Administrator")
# (Not Emma: a player, forum title "Supa Leet"; her two question threads on the 18.7 Update Forum were titled like notes)
POST = re.compile(r'<li class="postbit[^"]*" id="post_(\d+)">(.*?)</li>\s*(?=<li class="postbit|</ol>)', re.S)
NOTES_TITLE = re.compile(r'(patch|update|release|build)\s*(release\s*)?notes|changes text|^update notes$', re.I)
GERMAN = re.compile(r'allgemein|deutsch|german|français|french', re.I)
# Funcom posted German translations of the notes on the same board, as their own posts ("18.4.1 Update Release Notes
# (German Translation)", waldgeyst, tarib, genele) or after the English ("Here is the German translation:"): left out
GERMAN_WORDS = re.compile(r'\b(?:der|die|das|und|nicht|wurde|wurden|werden|ist|mit|für|auf|eine?[nmr]?|jetzt|kann|'
                          r'können|nun|sind|sollte|euch|ihr|wir|dem|den|des|zu|von|im|bei|länger)\b', re.I)
def german(lines):
    words = ' '.join(lines).split()
    head = plain(lines[0]) if lines else ''
    return (re.search(r'german|deutsch|übersetzung|update-notizen', head, re.I) is not None
            or (len(words) >= 8 and len(GERMAN_WORDS.findall(' '.join(lines))) / len(words) > 0.12))
def cut_translation(lines):
    k = next((i for i, l in enumerate(lines) if re.search(r'german translation|deutsche übersetzung|german version', l, re.I)), None)
    return lines[:k] if k else lines
threads = collections.defaultdict(list)
for sub in ('forum', 'forum_retry'):
    for r in rows(os.path.join(harvest, sub, 'done.tsv')):
        m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if m: threads[m.group(1)].append((int((re.search(r'/page(\d+)$', r[1]) or [0, 0])[1]), sub, r[8], wb(r[3], html.unescape(r[1]))))
for tid, pages in threads.items():
    title, board, posts = '', '', []
    got = set()
    page_url = {}
    for _, sub, f, u in sorted(set(pages)):
        s = open(os.path.join(harvest, sub, 'files', f), encoding='utf-8', errors='cp1252').read()
        if not title:
            tt = re.search(r'<title>(.*?)</title>', s, re.S)
            title = html.unescape(tt.group(1)).strip() if tt else ''
            bb = re.findall(r'class="navbit"><a href="forumdisplay\.php\?\d+-[^"]*">([^<]*)</a>', s)
            board = html.unescape(bb[-1]) if bb else ''
        for pid, p in POST.findall(s):
            if pid in got: continue
            got.add(pid)
            dd = re.search(r'class="date"[^>]*>(.*?)</span>', p, re.S)
            b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', p, re.S)
            who = re.search(r'member\.php\?\d+-([^"&]+)"', p)
            if not dd or not b: continue
            d = find_date(html.unescape(re.sub(r'<[^>]+>', ' ', dd.group(1))).replace('\xa0', ' '))[0]
            posts.append((d, pid, who.group(1).lower() if who else '?', b.group(1)))
            page_url[pid] = u
    official = re.fullmatch(r'update notes', board.strip(), re.I)
    if GERMAN.search(board) or NOT_LIVE.search(title): continue
    if not official and not (NOTES_TITLE.search(title) and posts and posts[0][2] in STAFF): continue
    title_v = [v for v in versions(find_date(title)[1]) if v not in range_starts(title)]
    newest = max(posts, key=lambda x: x[0]) if posts else None
    for d, pid, who, body in posts:
        if who not in STAFF and not official: continue
        if not official and pid != posts[0][1]: continue          # elsewhere, only the opening post
        lines = cut_translation(md_lines(body))
        if not lines or german(lines): continue
        lead = [v for v in versions(find_date(plain(lines[0]))[1]) if v not in range_starts(lines[0])]
        page_v = (lead[:1] or (title_v[-1:] if (newest and pid == newest[1]) or not official else []) or [''])[0]
        add_doc('forum', f'thread {tid} post {pid} ({board}, {who}): {title}', d, page_v, lines,
                page_v or (title_v[-1] if title_v else ''), url=page_url.get(pid, ''))

# forums.funcom.com, 2018-2020: the Patch Notes category, Funcom staff posts
for r in rows(os.path.join(harvest, 'funcomforum', 'topics.tsv'))[1:]:
    if len(r) < 6 or r[2] != 'Patch Notes': continue
    p = os.path.join(harvest, 'funcomforum', 'topics', f'{r[0]}.json')
    if not os.path.exists(p): continue
    j = json.load(open(p, encoding='utf-8'))
    # the version a topic's opening post is, from its title or decisions.tsv ("forums.funcom.com Patch Notes, "Game
    # Update - February 17"" is 18.8.46)
    tv = ([v for v, (dec, note, _) in decisions.items()
           if 'forums.funcom.com Patch Notes' in note and f'"{r[5]}"' in note] or versions(r[5]) or [''])[-1]
    for post in j.get('post_stream', {}).get('posts', []):
        if (post.get('username') or '').lower() not in STAFF: continue
        lines = md_lines(post.get('cooked', ''))
        lead = versions(find_date(plain(lines[0]))[1]) if lines else []
        add_doc('forum', f"forums.funcom.com/t/{r[1]}/{r[0]} post {post.get('post_number')} ({post.get('username')}): {r[5]}",
                post.get('created_at', '')[:10], (lead or [tv])[0] if post.get('post_number') == 1 or lead else '', lines,
                series_of(norm((lead or [tv])[0])[0]) if (lead or [tv])[0] else '18.8',
                url=f"https://forums.funcom.com/t/{r[1]}/{r[0]}/{post.get('post_number')}")

# 2001 fan sites: only their "Changes from A to B" sets (the rest of each page is the site's own)
fan = os.path.join(harvest, 'lostnotes', 'sites2001')
for r in rows(os.path.join(fan, 'done.tsv')):
    if len(r) < 9 or r[2] != 'ok' or 'html' not in r[4]: continue
    p = os.path.join(fan, 'files', r[8])
    if not os.path.exists(p): continue                     # two pages were quarantined by Windows Defender
    s = open(p, encoding='cp1252', errors='latin1').read()
    if not re.search(r'Changes\s+from\s+1[12]\.', s): continue
    host = re.sub(r'^https?://([^/:]+).*', r'\1', r[1])
    add_doc('fansite', f'{host} ({r[3][:8]}) {r[1][-80:]}', ts_date(r[3]), '', unfoot(md_lines(s[s.lower().find('<body'):])),
            url=wb(r[3], r[1]))

# The 2001-2003 forum: notes threads Funcom staff opened ("13.92 patch notes (going live Wednesday March 20)",
# Cosmik), not on the test boards, and the threads decisions.tsv names as a version's notes ("Cz (Funcom), 31 July
# 2003, forum "The change in the 14.9.1 update"")
TEST = re.compile(r'test ?live|test ?server|pre-update|next patch|preliminary|\bupcoming\b|\bin progress\b', re.I)
want = {}
for v, (dec, note, _) in decisions.items():
    if dec == 'keep: notes from the forum':
        m = re.search(r'forum "([^"]+)"', note)
        if m: want[m.group(1).lower()] = v
for line in gzip.open(forum_threads, 'rt', encoding='utf-8'):
    t = json.loads(line)
    if not t['posts'] or t.get('src') == 'prebeta': continue
    v = want.get(t['title'].strip().lower())
    p = t['posts'][0]
    if not v:
        tv = [x for x in versions(find_date(t['title'])[1]) if x not in range_starts(t['title'])]
        if (not tv or not NOTES_TITLE.search(t['title']) or p.get('a', '').lower() not in STAFF
                or TEST.search(t['board'] + ' ' + t['title']) or re.search(r'joke', t['title'], re.I)): continue
        v = tv[-1]
    for p in t['posts']:
        if p.get('a', '').lower() in STAFF:
            add_doc('forum', f"forum 2001-03 {t['key']} ({t['board']}, {p['a']}): {t['title']}", p['d'][:10], v, md_lines(p.get('h', '')))
        if v not in want.values(): break              # a notes thread: only its opening post
# Funcom's Discord (owner, 1 Dec 2026): the posts as copied, each filed under the version its date matches (a couple
# of days off is fine: 18.8.60's patch file is from 9 August 2021, the post from the 11th). Taken whole, not cut at
# its headings ("Fixed stuff." is all 18.8.56's post says), headed by the post's title or its date
DISCORD_HEAD, DISCORD_HOW = {}, {}
for r in rows(os.path.join(harvest, 'discord', 'patch_notes.tsv'))[1:]:
    if len(r) < 5: continue
    where = f"Funcom's Discord server, {r[0]}"
    DISCORD_HEAD[where] = r[3]                 # the post's title, or its date as Discord shows it
    # filed as a dated list (matched by its date), unless the post names its version ("18.8.29 Update Release Notes")
    DISCORD_HOW[where] = 'named' if r[2] == 'named in the post' else 'dated list, ' + r[2]
    add_doc('discord', where, r[0], r[1], r[4].split('\\n'))
print(len(docs), 'pages and posts:', dict(collections.Counter(d[0] for d in docs)))

# --- every set of notes, filed under its version ---
inv = {r['version']: r for r in __import__('csv').DictReader(open(os.path.join(harvest, 'inventory', 'versions.tsv'), encoding='utf-8'), delimiter='\t')}
# Lists headed only by a date, matched to versions by the inventory ("launcher 4 (Build Notes v13.8): Changes 28.02.02")
# (Funcom's site wrote "Client side update Monday September 8th 2003" where the launcher has "Update Monday ...")
def hkey(h): return re.sub(r'^client side ', '', re.sub(r'[^a-z0-9]+', ' ', h.replace('*', '').lower()).strip())
dated_to = {}
for v, r in inv.items():
    if r['dated list'] and r['dated list match']:
        h = re.match(r'.*?\): (.*?)(?:; other lists that fit:.*)?$', r['dated list'])
        if h: dated_to[hkey(h.group(1))] = (v, r['dated list match'])
for v, (dec, note, _) in decisions.items():        # the owner's own matches ("Probably launcher 18 (...): Update ...")
    if dec == 'keep: notes in a dated list':
        h = re.match(r'(?:Probably )?(?:launcher|Launcher) \d+ \([^)]*\): (.*?)(?:,| matched|\.(?:\s|$))', note)
        if h and hkey(h.group(1)) not in dated_to: dated_to[hkey(h.group(1))] = (v, 'decided')

# Each version's release day for matching dated lists: the owner's decided date, else its earliest patch file
from datetime import datetime as _dt
release = {}
for r in rows(os.path.join(harvest, 'inventory', 'evidence.tsv'))[1:]:
    if len(r) > 6 and r[6] == 'patch file' and r[5] and (r[0] not in release or r[5] < release[r[0]]): release[r[0]] = r[5]
PATCH_DAY = dict(release)       # the patch files' own days, before the owner's decided dates replace some of them
for v, (dec, note, dd) in decisions.items():
    if dd and not dd.startswith('<') and dd != 'unknown': release[v] = dd
def patch_match(d, series):
    if not series or d.startswith('?'): return None
    def gap(v): return (_dt.strptime(release[v], '%Y-%m-%d') - _dt.strptime(d, '%Y-%m-%d')).days
    # the nearest patch file from three days before the list to a day after it (Funcom posted 18.8.40's notes on 17
    # April 2019, its patch file 15 April; the list for 18.8.37 is dated 8 March, the day after 18.8.36's file)
    c = sorted((abs(gap(v)), v) for v in release if series_of(v) == series and -3 <= gap(v) <= 1)
    if not c or (len(c) > 1 and c[0][0] == c[1][0]): return None
    v = c[0][1]
    return v, 'dated list, ' + day_reason(v, d)
# How a dated list's day compares with its version's (content audit, 1 Dec 2026: the reason must name what was really
# compared): with the patch file's own day where there is one; else with the decided release day (15.2, 18.8.55)
def day_reason(v, d):
    if v in PATCH_DAY and release.get(v) == PATCH_DAY[v]:
        g = (_dt.strptime(PATCH_DAY[v], '%Y-%m-%d') - _dt.strptime(d, '%Y-%m-%d')).days
        return ('same day as its patch file' if g == 0 else
                f"{abs(g)} day{'s' if abs(g) > 1 else ''} {'before' if g > 0 else 'after'} its patch file")
    return 'the day it came out' if release.get(v) == d else 'probably'

# The version live on a day: the newest one released on or before it, counting only exact release dates (a patch
# file, the notes' own date, the day Funcom posted them, a news date, the owner's decision), not "saved by" bounds
EXACT = re.compile(r'(?:patch file|in the notes|notes posted|listed|decided)$')
live_v = sorted((r['best date'], [int(x) for x in v.split('.')], v) for v, r in inv.items()
                if re.fullmatch(r'\d{4}-\d\d-\d\d', r['best date'] or '') and EXACT.search(r['date from'] or '')
                and not re.search(r'drop|skipped|test build|beta start', decisions.get(v, ('',))[0]))
def live_at(d):
    if not d or d.startswith('?'): return ''
    before = [x for x in live_v if x[0] <= d]
    return before[-1][2] if before else ''
def release_of(v): return next((x[0] for x in live_v if x[2] == v), '')
def first_on(d): return next((x[2] for x in live_v if x[0] == d), '')

dated_v = sorted((r['best date'], v) for v, r in inv.items() if re.fullmatch(r'\d{4}-\d\d-\d\d', r['best date'] or '')
                 and not re.search(r'drop|skipped|test build', decisions.get(v, ('',))[0]))
def series_at(d):
    """the series live on d, or the one a patch file put up the next day starts (lists are sometimes dated a day
    early: "Wednesday April 23rd 2003" is 14.8, its patch file 24 April)"""
    if not d or d.startswith('?'): return ''
    d1 = (_dt.strptime(d, '%Y-%m-%d') + __import__('datetime').timedelta(days=1)).strftime('%Y-%m-%d')
    before = [v for bd, v in dated_v if bd <= d1]
    return series_of(before[-1]) if before else ''

entries = []       # version, heading, date, lines, source, where, doc date, how filed
unfiled = collections.Counter()
cut_docs = [(d, [dict(v=d[3], vs=[d[3]], d=d[2], head=DISCORD_HEAD[d[1]], lines=list(d[4]))] if d[0] == 'discord' else cut(list(d[4]), d[3]))
            for d in docs]
# versions some source gives notes of their own, under their number: a dated list matched to one of these by its
# patch file is a later update of it, not its notes (14.5's notes are "Changes v14.5.0"; "Changes 20.09.02" came after)
named_vs = {norm(t)[0] for d, sets in cut_docs if d[0] != 'fansite' and DISCORD_HOW.get(d[1], 'named') == 'named'
            for s in sets for t in s.get('vs') or [s['v']] if t}
named_vs -= {'18.8.37'}     # its only notes under its number are moved to 18.8.36 (MOVES, below)
# Notes Funcom posted ahead of an update and called preliminary (Silirrion's "these are preliminary update notes"
# for 17.3, two weeks early): left out where the version has its final notes, kept where they are all there is
# (owner, 30 Nov 2026). A leftover title on final notes ("Preliminary 18.1 Update Notes" on the release-day post)
# doesn't make them preliminary.
# So is a forum post titled "Pre-Update Notes" (owner, 1 Dec 2026: 18.4's, five days early, read as a stray box under
# its release notes); the only one in the forum harvest.
PRELIM = re.compile(r'these are preliminary|the preliminary (?:update|release|patch) notes', re.I)
for (source, where, ddate, page_v, lines, series_v), sets in cut_docs:
    prelim = any(PRELIM.search(l) for l in lines) or (source == 'forum' and re.search(r'\bpre-?update notes\b', where, re.I) is not None)
    for i, s in enumerate(sets):
        how = DISCORD_HOW[where] if source == 'discord' else 'named'
        v = s['v']
        if source == 'fansite' and (not v or not re.match(r'changes', s['head'], re.I)):
            unfiled[source] += 1; continue          # the site's own news ("Friday, July 20, 2001 4:50 PM EST")
        if source == 'fansite':                     # and the site's news after the copied notes ("posted by Ryangel")
            k = next((j for j, l in enumerate(s['lines']) if re.search(r'posted by|comments\s*:|add comment|^more\.\.\.|filed by', l, re.I)), None)
            if k is not None: s['lines'] = s['lines'][:k]
            # A copy of Funcom's notes is its list: items ("- ", "o ", "§ ") under short headings. The first long
            # paragraph after the list, or a line of the site's own links ("**- LA times.com interview about AO"),
            # is the site again (The Punching Bag's "That's about it, peeps..." after 12.3's notes)
            # (12.3.2's two items, then "Lord, it's almost a warm fuzzies Wednesday..."): once the list has begun,
            # the first line that is neither an item nor a short heading ends the copy
            items = 0
            for j, l in enumerate(s['lines']):
                t = l.strip()
                if re.match(r'(?:- |o |§ |\d+\. )', t) and not t.startswith('**-') and l == t: items += 1; continue
                if items and (len(plain(t).split()) > 8 or t.startswith('**-') or l != t):
                    s['lines'] = s['lines'][:j]; break
            if sum(len(plain(l).split()) for l in s['lines']) < 3: continue
        # Funcom's downtime announcements on its forum ("There will be downtime today for the 16.4.4 Client Update",
        # "What is the downtime for?"): dating evidence, not notes (owner, 30 Nov 2026); a few short lines that talk
        # of downtime. (Long notes that mention it, as 18.5's, stay.)
        if source == 'forum':
            # the "When is the downtime?" / "What is the downtime for?" questions and their answers, inside a post
            # that also has notes (Silirrion's 16.4.1: "Notum Wars Towers should be viewable from distance again.")
            keep, skip = [], False
            for l in s['lines']:
                if re.match(r'\*\*(?:when|what) is the downtime', l, re.I): skip = True; continue
                if skip: skip = False; continue
                keep.append(l)
            s['lines'] = keep
            while keep and SIGNATURE.match(keep[-1]): keep.pop()
            s['lines'] = keep
            if sum(len(plain(l).split()) for l in keep) < 3: unfiled['forum downtime notice'] += 1; continue
        if source == 'forum' and len(s['lines']) <= 4 and any(
                re.search(r'downtime|doentime|releasing (?:a|an|the)? ?(?:new |client )?update (?:today|at)', l, re.I) for l in s['lines'] + [s['head']]):
            unfiled['forum downtime notice'] += 1; continue
        if not v and s['head']:
            k = hkey(s['head'])
            # a page that is no one series (Funcom's "On Live Server" page): the series live on the list's date
            sv = series_v or series_at(s['d'])
            if k in dated_to: v, how = dated_to[k][0], 'dated list, ' + dated_to[k][1]
            elif s['d'] and not re.search(r'server\s*side', s['head'], re.I) and patch_match(s['d'], sv):
                # a client update dated near exactly one version's patch file in the series: 14.8.2's notes are
                # "Client side update Wednesday May 28th 2003", its patch file 28 May
                v, how = patch_match(s['d'], sv)
                if norm(v)[0] in named_vs: how = how.replace('dated list', 'dated update')
            else:
                # a dated update no version is matched to: filed with its series, as a later update
                later_v = next((x['v'] for x in sets[i + 1:] if x['v']), '')
                v, how = (sv or later_v), 'dated update in the series'
                # filed under the version live on its date (owner, 30 Nov 2026: "file by date"): the server-side
                # update of 4 June 2003 goes with 14.8.2 (28 May), not 14.8, so a reader of 14.8.2 sees it
                # A list dated the very day a version came out is that version's own notes (13.9.2's "Changes
                # 20.03.02"; Shadowlands' "Thursday September 4th 2003", kept with 15.0, the first of that day)
                lv = live_at(s['d'])
                if lv and release_of(lv) == s['d']:
                    v, how = first_on(s['d']), 'dated list, the day it came out'
                elif lv: v, how = lv, 'dated update, while it was the live version'
        if not v: unfiled[source] += 1; continue
        targets = s['vs'] if how == 'named' and len(s.get('vs', [])) > 1 else [v]
        for t in targets:
            key, build = norm(t)
            entries.append(dict(v=key, build=build, head=s['head'], d=s['d'], lines=s['lines'], source=source, prelim=prelim,
                                where=where, ddate=ddate, how=how if len(targets) == 1 else 'named, shared'))
# Funcom's notes as a fan site's news carried them (HARVEST/inventory/fan_notes.json: AO Stratics' news archive, read and
# picked out by hand, 2 Dec 2026), each with its version and day
_fn = os.path.join(harvest, 'inventory', 'fan_notes.json')
for r in json.load(open(_fn, encoding='utf-8')) if os.path.exists(_fn) else []:
    URL[r['where']] = r['url']
    key, build = norm(r['version'])
    entries.append(dict(v=key, build=build, head=r['heading'], d=r['date'], lines=r['lines'], source='fansite', prelim=False,
                        where=r['where'], ddate=f"{r['saved'][:4]}-{r['saved'][4:6]}-{r['saved'][6:]}", how=r['filed']))
print(len(entries), 'sets of notes; with no version:', dict(unfiled))

# --- the owner's corrections: notes a source files under the wrong version (version, text it holds, right version,
# why); see decisions.tsv for each ---
MOVES = [('18.8.37', 'March 2019 Subscription Offer rewards', '18.8.36',
          "moved from the launcher's \"18.8.37\" heading: Funcom's forum posted it on 7 March 2019, 18.8.36's patch file day"),
         # the live launcher's "17.9 Update Series" page later had 18.0's Legacy of the Xan notes put at its top; its 2008
         # copies, Funcom's forum and the news article give 17.9's own notes (Legacy of the Xan came with 18.0, Feb 2009)
         ('17.9', 'This update brings the highly anticipated Legacy Of The Xan booster', '18.0',
          "moved from the launcher's \"17.9 Update Series\" page, where it was added later: Legacy of the Xan came with 18.0"),
         # 12.6 was tested in four steps, 12.60 to 12.63, and 12.63 went live as 12.6 (Funcom's rintrah, 25 Sep 2001:
         # "12.6 is identical with 12.63"); the steps' notes are part of what went live (owner, 30 Nov 2026: fold them)
         ('12.6.1', 'Optimized server performance', '12.6', 'step: a step of 12.6 on the test server'),
         ('12.6.2', 'prevent rubberbanding', '12.6', 'step: a step of 12.6 on the test server'),
         ('12.6.3', 'Fixed a crash when zoning in Car shape', '12.6', 'step: a step of 12.6 on the test server'),
         # Shadowlands' notes of 4 September 2003 are 15.0.1's, the live servers' version that day, and those of 12
         # September a client patch after 15.0.4, which Shadowlands had opened on (AO Stratics; owner, 2 Dec 2026)
         ('15.0', 'new system for handling loss of experience', '15.0.1', 'dated list, the day it came out'),
         ('15.0.4', 'tweaked the Shadowknowledge (SK) system', '15.0.5', 'dated list, decided'),
         # 12.5 likewise: its message on the day it went live (23 August 2001) has the changes of 12.51, 12.52 and 12.52.1
         # (owner, 2 Dec 2026: fold them)
         ('12.5.1', 'Soldier mirror shields have had', '12.5', 'step: a step of 12.5 on the test server'),
         ('12.5.2', 'Removed pills of insurance', '12.5', 'step: a step of 12.5 on the test server'),
         ('12.5.2', 'amount of experience gained when killing a monster', '12.5', 'step: a step of 12.5 on the test server'),
         # the launcher's list dated "March 6, 2019" (Rubi-Ka 2019 opens) came out while 18.8.35 was live; 18.8.36 is
         # from 7 March (content audit, 1 Dec 2026)
         ('18.8.36', 'Now Available: Rubi-Ka 2019', '18.8.35', 'dated update, while it was the live version')]
# a list matched only "probably" whose version has a patch file within a day: say how close (14.8.1: the next day)
for e in entries:
    if e['how'] == 'dated list, probably' and e['d'] and e['v'] in PATCH_DAY and release.get(e['v']) == PATCH_DAY[e['v']]:
        g = (_dt.strptime(PATCH_DAY[e['v']], '%Y-%m-%d') - _dt.strptime(e['d'], '%Y-%m-%d')).days
        if -1 <= g <= 1: e['how'] = 'dated list, ' + day_reason(e['v'], e['d'])
for e in entries:
    for frm, has, to, why in MOVES:
        if e['v'] == frm and any(has in l for l in e['lines']):
            e['v'], e['how'] = to, (why if why.startswith('dated') else f'named, {why}')

# --- merge copies that say the same thing ---
# (the launcher writes some links as Textile, '"The Council Has Fallen!":/content/story/...')
def nline(l): return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'"([^"]+)":\S+', r'\1', l).lower()).strip()
def lineset(lines): return {x for x in (nline(l) for l in lines) if len(x) > 8}
import difflib as _dl
def missing(a_set, b_lines):
    """a's lines that b doesn't hold anywhere: not inside b's text (even split or joined differently), and no line of b
    nearly the same (a typo fixed, a word changed: "vicinty")"""
    bl = [x for x in (nline(l) for l in b_lines) if x]
    t = ' ' + ' '.join(bl) + ' '
    def near(x): return any(_dl.SequenceMatcher(None, x, y, autojunk=False).ratio() >= 0.85 for y in bl
                            if abs(len(x) - len(y)) <= 0.3 * max(len(x), len(y)))
    # (or the same start, worded a little differently after it: 18.1's city upkeep "will be destroyed" before the update;
    # or every word of it, in order, inside a longer line that says more: 18.4's launcher "OFAB Armor is no longer
    # no-drop", the forum's "Basic OFAB Armor is no longer no-drop - Improved/Penultimate OFAB is still no-drop")
    def inside(x):
        w = x.split()
        return any(len(y.split()) > len(w) and sum(m.size for m in _dl.SequenceMatcher(None, w, y.split(), autojunk=False)
                                                   .get_matching_blocks()) == len(w) for y in bl)
    return sorted(x for x in a_set if ' ' + x + ' ' not in t and not near(x) and not (len(x) > 80 and ' ' + x[:60] in t)
                  and not inside(x))
def covered(a, b):
    """how much of a's text b holds"""
    if not a: return 1.0
    return sum(1 for x in a if x in b) / len(a)
# A change, as against what surrounds the changes: a bulleted line; in a copy written without bullets (most of 2001's),
# a sentence of six words or more. Not a change: a "Patch date" line, a heading, a scrap of a few words, an
# introduction ("Here are the notes for the 17.9 update."), a row of links to other versions' notes.
BULLETS = ('-', '*', '•', 'o ', '+')
HEADING = re.compile(r'\s*\*\*[^*]+\*\*:?\s*')
INTRO = re.compile(r'(here (are|is|you go)|this (is|patch|week)|we (decided|have)|just so|the full list|(additional )?build notes|'
                   r'release notes for|the [\d ]+ update (was|which))')
def is_change(l, lines):
    x = nline(l)
    if len(x.split()) < 4 or x.startswith(('patch date', 'patched ')) or HEADING.fullmatch(l): return False
    if l.lstrip().startswith(BULLETS): return True
    full = [y for y in lines if y.strip()]
    bulleted = sum(1 for y in full if y.lstrip().startswith(BULLETS)) / max(1, len(full))
    return bulleted < 0.5 and len(x.split()) >= 6 and not INTRO.match(x) and '|' not in l
def real_missing(a_lines, b_lines, headings=False):
    """the changes in a that b lacks (and its headings, if asked)"""
    m = set(missing(lineset(a_lines), b_lines))
    return [l for l in a_lines if nline(l) in m and (is_change(l, a_lines) or headings and HEADING.fullmatch(l))]
MERGE_LOG = []
_lines_of = {}
notes_by_v = collections.defaultdict(list)
e_prelim = {e['where']: e['prelim'] for e in entries}
for e in sorted(entries, key=lambda e: (RANK[e['source']], -sum(len(l) for l in e['lines']))):
    ls = lineset(e['lines'])
    if not ls: continue
    src = {'source': e['source'], 'where': e['where'], 'date': e['ddate'], 'filed': e['how'], 'url': URL.get(e['where'], '')}
    _lines_of[id(src)] = e['lines']          # (a page can hold several sets: by the copy, not by its page)
    for g in notes_by_v[e['v']]:
        part = covered(ls, g['set']) >= 0.9                                  # a copy, or a part of it
        fuller = not part and covered(g['set'], ls) >= 0.9 and len(ls) > len(g['set'])   # a fuller copy
        if not (part or fuller): continue
        # Which text to keep: a fuller copy's, as before; and also a copy's that holds every change of the kept one and
        # more (code review, 1 Dec 2026: such a copy used to count as a part, and its extra lines were lost; 18.7's
        # "Weapon Changes", which the live launcher page lacks), unless it lacks a change or a heading of the kept one
        # (12.3's fan-site copy). Wording, line breaks and "Patch date" lines don't count. Changes the shown text lacks
        # are shown after it (below).
        extra, lost = real_missing(e['lines'], g['lines']), real_missing(g['lines'], e['lines'], headings=True)
        if fuller or (extra and not lost):
            g.update(head=e['head'] or g['head'], lines=e['lines'], set=ls, d=e['d'] or g['d'])
            g['sources'].insert(0, src); MERGE_LOG.append(('fuller', e['v'], e['where'], extra))
        else:
            g['sources'].append(src)
            if extra: MERGE_LOG.append(('left out', e['v'], e['where'], extra))
        break
    else:
        notes_by_v[e['v']].append(dict(head=e['head'], d=e['d'], lines=e['lines'], set=ls, how=e['how'],
                                       build=e['build'], sources=[src]))
# Lines another copy has that the shown text lacks, where neither copy holds all of the other (12.3's night vision
# goggles fix, 18.1's nano AC debuffs, five of 18.4's): shown after the notes as a set of their own, under the copies
# that have them, with no heading (plain_pages.py says what they are, outside Funcom's words), so nothing is lost and no
# text is made up from two copies. Not a change of its own (is_change), left out.
LEFT_OUT = []
for v in list(notes_by_v):
    out_gs = []
    for g in notes_by_v[v]:
        out_gs.append(g)
        add, by = [], []
        for sx in g['sources']:
            own = _lines_of[id(sx)]
            miss = set(missing(lineset(own), g['lines'] + add))
            new = [l for l in own if nline(l) in miss]
            for l in new:
                if not is_change(l, own): LEFT_OUT.append((v, sx['where'], nline(l)))
                else:
                    add.append(l.strip())
                    if sx not in by: by.append(sx)
        if add:
            # every copy that has one of these lines
            by = [sx for sx in g['sources'] if any(nline(l) in {nline(m) for m in _lines_of[id(sx)]} for l in add)]
            out_gs.append(dict(head='', d=g['d'], lines=add, set=lineset(add), how=g['how'],
                               build=g['build'], sources=[dict(s) for s in by], extra=True))
    notes_by_v[v] = out_gs
for m in MERGE_LOG:
    if m[0] == 'fuller' and m[3]: print('  shown text now a fuller copy:', m[1], m[2][:60], [l[:70] for l in m[3]][:3])
print('fuller copies chosen:', sum(1 for m in MERGE_LOG if m[0] == 'fuller'), '; lines a listed copy has and the shown text lacks:',
      len({(v, x) for v, w, x in LEFT_OUT}), 'in', len({v for v, w, x in LEFT_OUT}), 'versions')
# a preliminary post's sets go where the version has other notes of its own
for v, gs in notes_by_v.items():
    def pre(g): return all(e_prelim.get(x['where']) for x in g['sources'])
    if any(not pre(g) and g['how'].startswith('named') for g in gs):
        dropped = [g for g in gs if pre(g)]
        if dropped: print('preliminary notes left out:', v, len(dropped))
        notes_by_v[v] = [g for g in gs if not pre(g)]

# Copies that differ only in small ways are one copy (owner, 30 Nov 2026: 11.2's fan-site copy differs by
# "disapear"): word by word, every difference is a typo or a word or two changed, a bullet character ("o"), a leftover
# tag or "Read more" link, a "Patch date:" line, or a link written out ("http://forums...t=473775" for the launcher's
# link text). A copy with an item or a sentence the other lacks stays a differing copy.
import difflib
def nwords(lines):
    t = re.sub(r'(?:&#0?60;|<)/?[a-z]+(?:&#0?62;|>)', ' ', ' '.join(lines).lower())      # tags left in the text (15.5.4)
    return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'"([^"]+)":\S+', r'\1', t)).split()
TRIVIAL_WORDS = {'o', '060', '062', 'u', 'b', 'i', 'a', 'font', 'read', 'more', 'sic', 'yay', 'the'}
def trivial_op(x):
    s = ' '.join(x)
    return (len(x) <= 3 or set(x) <= TRIVIAL_WORDS or re.fullmatch(r'patch date [a-z0-9 ]{0,30}', s) is not None
            or re.fullmatch(r'http [a-z0-9 ]+', s) is not None)
def near_copy(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ops = [(a[i1:i2], b[j1:j2]) for t, i1, i2, j1, j2 in sm.get_opcodes() if t != 'equal']
    def extra(x):          # a "Patch date:" line, a written-out link or stray characters: not counted as changed words
        return re.fullmatch(r'(?:patch date [a-z0-9 ]{0,30}|http [a-z0-9 ]+)', ' '.join(x)) is not None or set(x) <= TRIVIAL_WORDS
    small = sum(max(len(x), len(y)) for x, y in ops if not (extra(x) and extra(y)))
    # a number or a negation changed is never small (code review, 1 Dec 2026: "10 to 5" and "10 to 8", "now" and "no
    # longer" would have merged as one copy)
    NEG = {'not', 'no', 'never', 'longer', 'cannot', 'none', 'nor', 'without', 't'}
    def meaning(x, y):
        if extra(x) and extra(y): return False
        # (not the "<" and ">" left as "060"/"062" by escaped tags: 15.5.4's "&#060;groupname&#062;")
        def nums(z): return {w for w in (re.sub(r'^0?6[02]', '', v) for v in z) if re.search(r'\d', w)}
        return nums(x) != nums(y) or bool((set(x) ^ set(y)) & NEG)
    return (all(trivial_op(x) and trivial_op(y) and not meaning(x, y) for x, y in ops)
            and small <= 0.1 * max(len(a), 1) + 3)
# The owner's call (30 Nov 2026, "fold them"): forum copies with the same changes plus a sentence of Funcom's chat
# ("This is another fix patch...", "(e.g. Mongo's troll)") are the same copy too
FOLD = {'18.7.4', '18.8.3', '18.8.5'}
merged_near = 0
for v, gs in notes_by_v.items():
    keep = []
    for g in gs:
        w = nwords(g['lines'])
        k = next((k for k in keep if not k['build'] and not g['build'] and not k.get('extra') and not g.get('extra') and k['how'].startswith('dated update') == g['how'].startswith('dated update')
                  and (near_copy(nwords(k['lines']), w) or (v in FOLD and k['how'].startswith('named') and g['how'].startswith('named')))), None)
        if k: k['sources'] += g['sources']; merged_near += 1
        else: keep.append(g)
    notes_by_v[v] = keep
print('near-identical copies merged:', merged_near)

# A short headless set beside a version's own notes that is a pointer or an introduction, not notes ("Here are the
# release notes for the update today:", "Here you go guys enjoy!", "Release notes for the 17.0 game update"): left out
SCRAP = 0
for v, gs in notes_by_v.items():
    longest = max((len(nwords(g['lines'])) for g in gs if g['how'].startswith('named')), default=0)
    # also a caption that only names another version's notes, even with nothing beside it: Funcom's 2007 list titled
    # 14.4's entry "Release Notes for Version 14.4.2", whose notes are 14.4.2's (14.4 is the series; owner, 1 Dec 2026)
    def pointer(g): return re.fullmatch(r'\s*release notes for (the )?(version )?[\d.]+( series)?\.?\s*', ' '.join(g['lines']), re.I)
    def scrap(g): return (not g['head'] and not g['build'] and not any(l.lstrip().startswith('- ') for l in g['lines'])
                          and (len(nwords(g['lines'])) < min(35, longest) or bool(pointer(g))))
    SCRAP += sum(1 for g in gs if scrap(g))
    notes_by_v[v] = [g for g in gs if not scrap(g)]
print('pointer and introduction scraps left out:', SCRAP)

# --- write ---
with open(os.path.join(out, 'left_out.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tcopy\tline (simplified)\n')
    for r in sorted(set(LEFT_OUT), key=lambda r: ([int(n) for n in r[0].split('.')], r[2], r[1])): f.write('\t'.join(r) + '\n')
# --- write ---
def vkey(v): return [int(x) for x in v.split('.')]
allv = sorted(set(inv) | set(notes_by_v), key=vkey)
# Each version's date as shown. A decided date (decisions.tsv) wins. A "saved by" date (the earliest saved copy of its
# notes) is only "no later than", and can be months late (content audit, 1 Dec 2026: 13.2.1-13.2.4 dated 2007, the
# 2001 step versions on 27 December, after the versions that followed them): it is brought back to the day of the next
# version in its series, or to the inventory's "not after" (the next release in order), whichever is earlier, and says
# which version came after it ("saved by, before 12.6").
DATE, DATE_FROM = {}, {}
for v in allv:
    r = inv.get(v, {})
    dd = decisions.get(v, ('', '', ''))[2]
    DATE[v], DATE_FROM[v] = (('', 'decisions.tsv, unknown') if dd == 'unknown' else (dd, 'decisions.tsv, decided')
                             if dd and not dd.startswith('<') else (r.get('best date', ''), r.get('date from', '')))
for k in range(len(allv) - 1, -1, -1):
    v = allv[k]
    if not DATE_FROM[v].endswith('saved by') or not DATE[v]: continue
    cands = []
    # (not a test-server date, which is "no earlier than", nor a dropped number)
    nxt = next((x for x in allv[k + 1:] if x.split('.')[:2] == v.split('.')[:2] and DATE.get(x)
                and not DATE_FROM[x].endswith('test thread') and not decisions.get(x, ('',))[0].startswith('drop')), None)
    if nxt: cands.append((DATE[nxt], nxt))
    na = inv.get(v, {}).get('not after', '')
    if na:
        # (named after a version whose date is firm where one shares the day: 11.5.12 "before 12.1", not "before 12.0")
        same = [x for x in allv[k + 1:] if DATE.get(x) == na]
        by = next((x for x in same if not DATE_FROM[x].endswith(('saved by', 'on or before', 'test thread', 'first post'))),
                  same[0] if same else None)
        if by: cands.append((na, by))
    if cands and min(cands)[0] < DATE[v]:
        d, by = min(cands)
        # (named after the version whose own date it is: 11.5.2 to 11.5.12 all "before 12.1")
        if ', before ' in DATE_FROM[by]: by = DATE_FROM[by].rsplit(', before ', 1)[1]
        DATE[v], DATE_FROM[v] = d, f'{DATE_FROM[v]}, before {by}'
# One note per version (owner, 5 Dec 2026: "users expect one note per patch number"): where a version had a second copy
# of its notes that differs, Funcom's notes for its test-server steps, a list of the next day or a client build's notes,
# inventory/combined_notes.json holds the one note shown instead, written by hand from all of them and reviewed by the
# owner: the fullest copy, with the lines only the others have put where they belong. The other sets are kept under
# "combined_from" (their sources still listed in copies.csv), and "note" says on the page what was combined. "base" is a
# fingerprint of the notes it was written from: if they change, the build stops until the combined note is redone.
import hashlib
# Funcom's one list for two versions of the same day ("18.3.9/18.3.10 Update Notes") is shown once, on the later version;
# the earlier one's page has a line saying so, as 18.6.7's does (owner, 5 Dec 2026: every change once)
SHARED_WITH = {'18.3.9': '18.3.10'}
COMBINED = json.load(open(os.path.join(harvest, 'inventory', 'combined_notes.json'), encoding='utf-8'))
_unknown = sorted(set(COMBINED) - set(notes_by_v))
if _unknown: sys.exit('extract_notes.py: combined_notes.json has notes for versions with none: ' + ', '.join(_unknown))
def combine(v, notes):
    c = COMBINED[v]
    own = [n for n in notes if not n['filed'].startswith('dated update')]
    base = hashlib.sha1('\n\n'.join(n['text'] for n in own).encode()).hexdigest()[:12]
    if base != c['base']:
        sys.exit(f'extract_notes.py: the notes of {v} changed since its combined note was written (inventory/combined_notes.json); redo it')
    main = dict(own[0], text=c['text'], heading=c.get('heading', own[0]['heading']), combined=c['note'],
                combined_from=[dict(set=k, heading=n['heading'], sources=n['sources']) for k, n in enumerate(notes, 1) if any(n is o for o in own[1:])])
    main.pop('extra', None)
    bad = [m for m in re.findall(r'\{set:(\d+)', c['note']) if int(m) not in {p['set'] for p in main['combined_from']}]
    if bad: sys.exit(f'extract_notes.py: the combined note of {v} names set {", ".join(bad)}, not one of the sets it was made from')
    return [main] + [n for n in notes if n['filed'].startswith('dated update')]
summary = []
for v in allv:
    r = inv.get(v, {})
    dec, note, _ = decisions.get(v, ('', '', ''))
    gs = notes_by_v.get(v, [])
    # the version's own notes first, then later dated updates; within each, the order the sources give
    def later(how): return how.startswith('dated update')
    gs.sort(key=lambda g: (later(g['how']), not g['how'].startswith('named'), g['d'] or '9999'))
    notes = [dict(heading=g['head'], date=g['d'], text='\n'.join(g['lines']), filed=g['how'],
                  build=g['build'], sources=g['sources'], **({'extra': True} if g.get('extra') else {})) for g in gs]
    if v in COMBINED: notes = combine(v, notes)
    if v in SHARED_WITH: notes = [n for n in notes if n['filed'].startswith('dated update')]     # (its line says whose)
    doc = dict(version=v, date=DATE[v], date_from=DATE_FROM[v], decision=dec, note=note,
               inventory_notes_in=r.get('notes in', ''), notes=notes)
    json.dump(doc, open(os.path.join(out, 'versions', f'{v}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'versions', f'{v}.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# {v}\n\n')
        if doc['date']: f.write(f"Date: {doc['date']} ({doc['date_from']})\n\n")
        if dec: f.write(f'Decision: {dec}. {note}\n\n')
        if not notes: f.write('No notes found.\n')
        for n in notes:
            f.write(f"## {n['heading'] or v}" + (f" ({n['filed']})" if n['filed'] != 'named' else '') + '\n\n')
            f.write('Found in: ' + '; '.join(f"{s['where']}" + (f", {s['date']}" if s['date'] else '')
                                             for s in n['sources'] + [s for p in n.get('combined_from', []) for s in p['sources']]) + '\n\n')
            f.write(n['text'] + '\n\n')
    own = [n for n in notes if not later(n['filed'])]
    # (a series name, 14.2, has no notes of its own: they are under 14.2.1)
    inv_has = ((bool([x for x in r.get('notes in', '').split(', ') if x and 'preliminary' not in x]) or bool(r.get('dated list'))
                or dec in ('keep: notes in a dated list', 'keep: notes from the forum', "keep: notes from Funcom's Discord"))
               and dec != 'keep: series name')
    check = ('inventory has notes, none pulled' if inv_has and not own else
             'notes pulled, inventory has none' if own and not inv_has and r else
             'not in the inventory' if not r else '')
    summary.append([v, str(len(own)), str(len(notes) - len(own)), str(sum(len(n['text']) for n in own)),
                    ', '.join(sorted({s['source'] for n in own for s in n['sources'] + [s for p in n.get('combined_from', []) for s in p['sources']]})),
                    r.get('notes in', ''), dec, check])
with open(os.path.join(out, 'summary.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tsets of notes\tlater dated updates\tcharacters\tpulled from\tinventory notes in\tdecision\tcheck\n')
    for s in summary: f.write('\t'.join(s) + '\n')
c = collections.Counter(s[7] for s in summary)
print(f"{len(allv)} versions: {sum(1 for s in summary if s[1] != '0')} with notes pulled;", dict(c))

# --- index.html, to read ---
def esc(s): return html.escape(str(s))
def md_html(text):
    o = []
    for l in text.split('\n'):
        ind = (len(l) - len(l.lstrip(' '))) // 2
        l = l.strip()
        lst = l.startswith('- ')
        if lst: l = l[2:]
        h = esc(l)
        h = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', h)
        o.append(f'<div class="{"li" if lst else "p"}" style="margin-left:{ind * 1.2 + (1 if lst else 0)}em">{"• " if lst else ""}{h}</div>')
    return '\n'.join(o)
with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('''<!doctype html><meta charset="utf-8"><title>Patch notes, pulled</title>
<style>body{font:14px/1.45 system-ui,sans-serif;margin:0;display:flex;height:100vh}
#nav{width:15em;overflow:auto;border-right:1px solid #ccc;padding:.5em;flex:none}#nav a{display:block;text-decoration:none;color:#036;padding:1px 4px}
#nav a.none{color:#999}#nav a.chk{color:#b00}#main{overflow:auto;padding:1em 2em;flex:1}h2{margin:.2em 0}h3{margin:1.2em 0 .2em;font-size:1.05em}
.src{color:#666;font-size:12px;margin-bottom:.4em}.p{margin:.25em 0}.li{margin:.1em 0}.dec{background:#f4f4e8;padding:.4em .6em}
.ver{border-bottom:2px solid #036;margin-bottom:2em;padding-bottom:1em}</style>
<div id="nav">''')
    for s in summary:
        cls = 'chk' if s[7] else 'none' if s[1] == '0' else ''
        f.write(f'<a class="{cls}" href="#v{esc(s[0])}">{esc(s[0])} <small>{esc(s[1])}{"+" + s[2] if s[2] != "0" else ""}</small></a>')
    f.write('</div><div id="main"><p>Each version\'s notes as pulled from the saved pages. Grey: no notes; red: this and the inventory disagree.</p>')
    for v, s in zip(allv, summary):
        d = json.load(open(os.path.join(out, 'versions', f'{v}.json'), encoding='utf-8'))
        f.write(f'<div class="ver" id="v{esc(v)}"><h2>{esc(v)}</h2><div class="src">{esc(d["date"])} ({esc(d["date_from"])})'
                f'{" · <b>" + esc(s[7]) + "</b>" if s[7] else ""}</div>')
        if d['decision']: f.write(f'<div class="dec">{esc(d["decision"])}: {esc(d["note"])}</div>')
        for n in d['notes']:
            f.write(f'<h3>{esc(n["heading"] or v)}{" <small>(" + esc(n["filed"]) + ")</small>" if n["filed"] != "named" else ""}</h3>')
            f.write('<div class="src">' + esc(' · '.join(x['where'] + (', ' + x['date'] if x['date'] else '') for x in n['sources'])) + '</div>')
            f.write(md_html(n['text']))
        f.write('</div>')
    f.write('</div>')
