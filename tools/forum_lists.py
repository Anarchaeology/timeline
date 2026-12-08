# The Timeline forum's own pages: its home (the two boards), each board's thread list (paged, oldest first) and search.
#   python -I forum_lists.py SITE
# Run after thread_links.py and dev_letters.py: reads each hosted thread's first page, SITE/t/<key>.html (its "tf-info"
# block: board, title, who started it, when, posts, versions, pages), and writes SITE/forum/index.html,
# SITE/forum/<board>.html (and <board>-<n>.html), SITE/forum/search.html and SITE/data/forum-threads.csv. Search is Pagefind, as in the forum archive:
#   npx pagefind@1.3.0 --site SITE --glob "t/*.html" --output-subdir forum/pagefind
import sys, os, re, json, html, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forum_skin as S
from datetime import datetime
site = sys.argv[1]
esc = html.escape
PER = 50                                         # threads per list page, as the forum's own lists
BOARDS = {'threads': ('Patch and event threads', "The forum threads linked by the timeline, from Funcom's forums of 2001 to 2023."),
          'articles': ("Funcom's letters and articles", "Funcom's own columns and news: letters from the game director, Friday with Means, monthly updates and more.")}
def nice(d):
    for f, o in (('%Y-%m-%d', '%#d %b %Y' if os.name == 'nt' else '%-d %b %Y'),):
        try: return datetime.strptime(d[:10], f).strftime(o)
        except ValueError: pass
    return d
t_dir = os.path.join(site, 't')

# Each thread's bar above its first post says where the timeline links it, read from the built timeline (owner, 2 Dec
# 2026): the version pages that link it (their forum threads, their developers' letters; a thread about 14.2 is on
# 14.2.1's page) and the events that do (data/event_links.json). So run this after build_site.py.
def vkey(v): return [int(x) for x in v.split('.')]
def ev_slug(m): return re.sub(r'[^a-z0-9]+', '-', m.lower()).strip('-')[:60].rstrip('-')        # as build_site.py
ON_V, ON_E = collections.defaultdict(set), collections.defaultdict(list)
for f in os.listdir(os.path.join(site, 'v')):
    s = open(os.path.join(site, 'v', f), encoding='utf-8').read()
    for k in re.findall(r'href="\.\./t/([A-Z]\w+?)(?:-\d+)?\.html', s): ON_V[k].add(f[:-5])
_el = os.path.join(site, 'data', 'event_links.json')
for ev, ls in (json.load(open(_el, encoding='utf-8')).items() if os.path.exists(_el) else []):
    for x in ls:
        m = re.match(r't/([A-Z]\w+?)(?:-\d+)?\.html', x[1])
        if m and ev not in ON_E[m.group(1)]: ON_E[m.group(1)].append(ev)
# and the events whose sources link it (events.html: Funcom's 2004 news story of the first level 220)
_ev = os.path.join(site, 'events.html')
if os.path.exists(_ev):
    for sec in re.findall(r'<section class="ev-src"[^>]*>(.*?)</section>', open(_ev, encoding='utf-8').read(), re.S):
        h = re.search(r'<h2><span class="when">.*?</span>(.*?)</h2>', sec, re.S)
        ev = html.unescape(re.sub(r'<[^>]+>', '', h.group(1))).strip() if h else ''
        for k in re.findall(r'href="t/([A-Z]\w+?)(?:-\d+)?\.html', sec):
            if ev and ev not in ON_E[k]: ON_E[k].append(ev)
BAR = re.compile(r'<div class="thead smallfont tf-bar"[^>]*>.*?</div>(?=<article)', re.S)
n_bars = 0
for f in os.listdir(t_dir):
    m = re.match(r'([A-Z]\w+?)(?:-\d+)?\.html$', f)
    if not m: continue
    k = m.group(1)
    vs = ' '.join(f'<a href="../v/{esc(v)}.html">{esc(v)}</a>' for v in sorted(ON_V.get(k, ()), key=vkey))
    # an event to its note on the events page, as a version goes to its page: the note says why the thread matters
    # (owner, 6 Dec 2026; it went to the event's row on the timeline)
    evs = ' · '.join(f'<a href="../events.html#{ev_slug(e)}">{esc(e)}</a>' for e in ON_E.get(k, []))
    on = ' · '.join(x for x in (vs, evs) if x)
    bar = f'<div class="thead smallfont tf-bar" data-pagefind-ignore>On the timeline: {on}</div>' if on else ''
    p = os.path.join(t_dir, f)
    s = open(p, encoding='utf-8').read()
    new = BAR.sub('', s)
    if bar: new = new.replace('<article class="tborder post"', bar + '<article class="tborder post"', 1)
    # the lists show the same versions
    new = re.sub(r'("versions": )\[[^\]]*\]', lambda mm: mm.group(1) + json.dumps(sorted(ON_V.get(k, ()), key=vkey)), new, count=1)
    if new != s: open(p, 'w', encoding='utf-8', newline='\n').write(new)
    n_bars += bool(bar)
print('bars:', n_bars, 'pages')

items = collections.defaultdict(list)
for f in sorted(os.listdir(t_dir)):
    if not f.endswith('.html') or re.search(r'-\d+\.html$', f): continue
    s = open(os.path.join(t_dir, f), encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="tf-info">(.*?)</script>', s, re.S)
    if not m: continue
    j = json.loads(m.group(1).replace('<\\/', '</'))
    items[j['board']].append(j)
out = os.path.join(site, 'forum')
os.makedirs(out, exist_ok=True)

# --- every thread and article as one table: data/forum-threads.csv, so an agent can find a thread with one request
# rather than paging through the lists (GitHub Pages refuses a visitor who fetches many pages quickly), as the forum
# archive's data/threads.csv. One row per thread, oldest first. "posts" is the thread's own count on Funcom's forum;
# "saved" the posts on its pages here, the count the lists show (owner, 8 Dec 2026: the number we have, as the forum archive) (code review of #28: 19 threads are saved only in part). "gaps" is the thread's own
# sentence on what wasn't saved, read from its last page, which alone carries a note such as "This thread continued
# after 2003" (code review of #28); "source" and "source_url" its link to the copy it was rebuilt from (or Funcom's original).
SRC = re.compile(r'<p class="smallfont tf-source">(.*?)</p>', re.S)
def plain(t): return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
rows = []
for board, ts in items.items():
    for j in ts:
        pages = [open(os.path.join(t_dir, f'{j["key"]}{"" if i == 1 else f"-{i}"}.html'), encoding='utf-8').read()
                 for i in range(1, j['pages'] + 1)]
        saved = j['saved'] = sum(s.count('<article class="tborder post"') for s in pages)
        m = SRC.search(pages[-1])
        p = m.group(1) if m else ''
        a = re.search(r'<a href="([^"]*)">([^<]*)</a>', p)
        gaps = plain(p[:a.start()] if a else p)
        source, url = '', ''
        if a:
            url = html.unescape(a.group(1))
            after = re.match(r'\s*\(([^)]*)\)', p[a.end():])
            source = plain(after.group(1)) if after else ''
        if p.startswith("Funcom's website"): source, gaps = "Funcom's website", ''     # an article's "Funcom's website · date"
        rows.append([j['key'], f'https://anarchaeology.github.io/timeline/t/{j["key"]}.html', BOARDS[board][0], j['title'], j['by'],
                     j['started'], j['posts'], saved, j['pages'], '; '.join(j['versions']), '; '.join(ON_E.get(j['key'], [])), gaps,
                     source, url])
rows.sort(key=lambda r: (r[5], r[0]))
os.makedirs(os.path.join(site, 'data'), exist_ok=True)
with open(os.path.join(site, 'data', 'forum-threads.csv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['thread', 'url', 'board', 'title', 'by', 'started', 'posts', 'saved', 'pages', 'patches', 'events', 'gaps', 'source',
                'source_url'])
    w.writerows(rows)
print('forum-threads.csv:', len(rows), 'threads')

def multipage(j):
    if j['pages'] <= 1: return ''
    return (' <span class="smallfont">(<img src="img/multipage.gif" alt="Multi-page thread" width="8" height="10"> '
            + ' '.join(f'<a href="../t/{esc(j["key"])}{"" if i == 1 else f"-{i}"}.html">{i}</a>' for i in range(1, j['pages'] + 1)) + ')</span>')
def row(j):
    vs = ' '.join(f'<a href="../v/{esc(v)}.html">{esc(v)}</a>' for v in j['versions'])
    return (f'<tr><td class="tf-icon"><img src="img/post_old.gif" alt="" width="15" height="15"></td>'
            f'<td><a class="tf-title" href="../t/{esc(j["key"])}.html">{esc(j["title"])}</a>{multipage(j)}'
            + (f'<span class="tf-v smallfont">{vs}</span>' if vs else '') + '</td>'     # beside the title (owner, 2 Dec 2026)
            f'<td class="tf-hide">{esc(j["by"])}</td><td class="tf-date">{esc(nice(j["started"]))}</td>'
            f'<td class="tf-num tf-hide">{j["saved"]:,}</td></tr>')
def pages_nav(board, n, cur):
    if n <= 1: return ''
    links = ' '.join(f'<strong>{i}</strong>' if i == cur else f'<a href="{board}{"" if i == 1 else f"-{i}"}.html">{i}</a>' for i in range(1, n + 1))
    return f'<nav class="tborder tf-pages smallfont"><span class="alt1">Page {cur} of {n}</span> <span class="alt2">{links}</span></nav>'

for f in os.listdir(out):           # last build's list pages go first, so a list that got shorter leaves none behind
    if re.fullmatch(r'(?:threads|articles)(?:-\d+)?\.html', f): os.remove(os.path.join(out, f))
for board, (name, about) in BOARDS.items():
    ts = sorted(items[board], key=lambda j: (j['started'], j['title']))
    n = max(1, (len(ts) + PER - 1) // PER)
    for cur in range(1, n + 1):
        chunk = ts[(cur - 1) * PER:cur * PER]
        body = (f'<div class="tborder tf-thread-head"><h1 class="tcat">{esc(name)}</h1><p class="alt1 smallfont tf-meta">{esc(about)} '
                f'{len(ts):,} threads, oldest first.</p></div>' + pages_nav(board, n, cur)
                + '<table class="tf-list"><thead><tr><th></th><th>Thread</th><th class="tf-hide">Started by</th><th>Started</th>'
                  '<th class="tf-num tf-hide">Posts</th></tr></thead><tbody>' + ''.join(row(j) for j in chunk) + '</tbody></table>'
                + pages_nav(board, n, cur))
        crumbs = [('Timeline forum', 'index.html'), (name, None)]
        open(os.path.join(out, f'{board}{"" if cur == 1 else f"-{cur}"}.html'), 'w', encoding='utf-8', newline='\n').write(
            S.page(name, '../', crumbs, body, desc=about).replace('href="../forum/', 'href="').replace('src="../forum/', 'src="').replace('action="../forum/', 'action="'))

# the home page: the two boards, as the forum's own board list
def board_row(board):
    ts = items[board]
    years = sorted(j['started'][:4] for j in ts if j['started'][:4].isdigit())
    span = f'{years[0]}-{years[-1]}' if years else ''
    newest = max(ts, key=lambda j: j['started']) if ts else None
    return (f'<tr><td class="tf-icon"><img src="img/forum_old.gif" alt="" width="32" height="32"></td>'
            f'<td><a class="tf-title" href="{board}.html">{esc(BOARDS[board][0])}</a><span class="tf-sub">{esc(BOARDS[board][1])}</span></td>'
            f'<td class="tf-hide">{esc(span)}</td><td class="tf-num">{len(ts):,}</td><td class="tf-num tf-hide">{sum(j["saved"] for j in ts):,}</td></tr>')
# a shared link's card for the front page and search: the intro's first sentence (owner, 3 Dec 2026)
FRONT = ("The forum threads and Funcom articles linked by the Timeline, from Funcom's Anarchy Online forums of 2001 to 2023, "
         'shown the way the forum looked in 2005-06.')
intro = ('<div class="tborder"><div class="alt1 tf-intro smallfont">'
         "<p>The forum threads and Funcom articles linked by the <a href=\"../index.html\">Timeline</a>, from Funcom's Anarchy Online "
         "forums of 2001 to 2023, shown the way the forum looked in 2005-06. Each links the copy it was rebuilt from.</p>"
         '<p>The threads from 2001-03 are also in the <a href="https://anarchaeology.github.io/forums/">forum archive</a>, '
         'with the rest of those years\' forum.</p></div></div>')
body = (f'<div class="tborder tf-thread-head"><h1 class="tcat">Timeline forum</h1></div>' + intro
        + '<table class="tf-list"><thead><tr><th></th><th>Forum</th><th class="tf-hide">Years</th><th class="tf-num">Threads</th>'
          '<th class="tf-num tf-hide">Posts</th></tr></thead><tbody>' + ''.join(board_row(b) for b in BOARDS) + '</tbody></table>')
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write(
    # the timeline's llms.txt (which lists data/forum-threads.csv), on the front page only, as the forum archive does it
    S.page('Timeline forum', '../', [('Timeline forum', None)], body, desc=FRONT,
           head_extra='<link rel="alternate" type="text/plain" href="../llms.txt" title="For AI agents: where the data is">').replace('href="../forum/', 'href="').replace('src="../forum/', 'src="').replace('action="../forum/', 'action="'))

# search: Pagefind's interface, as in the forum archive; a search from the box in the header arrives as ?q=
search = ('<div class="tborder tf-thread-head"><h1 class="tcat">Search the Timeline forum</h1></div>'
          # the pages are under SITE/t, the index under SITE/forum/pagefind; a post's address is #p<id> (search.js)
          '<div class="tborder"><div class="alt1 tf-intro"><link href="pagefind/pagefind-ui.css" rel="stylesheet"><div id="search" data-base=".." data-post="p"></div></div></div>'
          '<script src="pagefind/pagefind-ui.js"></script><script src="search.js"></script>')
open(os.path.join(out, 'search.html'), 'w', encoding='utf-8', newline='\n').write(
    S.page('Search', '../', [('Timeline forum', 'index.html'), ('Search', None)], search, search=False, desc=FRONT)
    .replace('href="../forum/', 'href="').replace('src="../forum/', 'src="').replace('action="../forum/', 'action="'))
print('Timeline forum:', {b: len(v) for b, v in items.items()})
