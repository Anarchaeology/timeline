# Forum threads about each version, for the Timeline's version pages (owner, 1 Dec 2026: Timeline focus, no forum of
# our own; threads as single pages, "capsules"):
#   2001-2003  linked to the Anarchaeology forum archive (anarchaeology.github.io/forums/thread/<id>.html), already
#              hosted there
#   2004 on    hosted here as a capsule each, SITE/t/<key>.html, from the saved pages, so they don't depend on the
#              Wayback Machine (slow, sometimes offline) or forums.funcom.com (which could close); each links its original
#   python -I thread_links.py HARVEST SITE
# Reads HARVEST/taste_sort.tsv (the threads the owner's sort kept: "keep" and "funcom"), the saved 2004-2015 pages
# (HARVEST/forum, forum_retry, events/rebalance) and forums.funcom.com topics (HARVEST/funcomforum, announcements).
# Writes SITE/t/*.html and SITE/data/forum_links.json: {version: [[title, url, posts, started], ...]}, most posts first.
import sys, os, re, csv, json, html, shutil, collections, urllib.parse
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aover import norm
from post_html import read_page
import forum_skin as S

harvest, site = sys.argv[1:3]
esc = html.escape
def plain(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()


# ---------- where the saved copies are ----------
pages = collections.defaultdict(list)             # thread id -> [(page, path, wayback url)]
for sub in ('forum', 'forum_retry'):
    done = os.path.join(harvest, sub, 'done.tsv')
    for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')) if os.path.exists(done) else []:
        m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if not m: continue
        n = int((re.search(r'/page(\d+)$', r[1]) or [0, 1])[1])
        pages[m.group(1)].append((n, os.path.join(harvest, sub, 'files', r[8]), f'https://web.archive.org/web/{r[3]}/{html.unescape(r[1])}'))
reb = os.path.join(harvest, 'events', 'rebalance')
for f in os.listdir(reb) if os.path.isdir(reb) else []:
    m = re.fullmatch(r't(\d+)\.html', f)
    if m and m.group(1) not in pages: pages[m.group(1)].append((1, os.path.join(reb, f), ''))
_later = collections.defaultdict(list)            # fetched later: wb_t<id>.html (page 1), wb3_t<id>_p<n>_<timestamp>.html
for f in os.listdir(reb) if os.path.isdir(reb) else []:
    m = re.fullmatch(r'wb_t(\d+)\.html', f) or re.fullmatch(r'wb3_t(\d+)_p(\d+)_(\d+)\.html', f)
    if not m: continue
    n = int(m.group(2)) if m.re.groups > 1 else 1
    wb = f'https://web.archive.org/web/{m.group(3)}/http://forums.anarchy-online.com/showthread.php?t={m.group(1)}' if m.re.groups > 1 else ''
    _later[m.group(1)].append((n, os.path.join(reb, f), wb))
for tid, ps in _later.items():
    if tid not in pages: pages[tid].extend(ps)
# dungeon threads saved from the Wayback by the dungeon research (page 1 each): HARVEST/events/dungeons/<id>.html
_dt = os.path.join(harvest, 'events', 'dungeons', 'dungeon_threads.tsv')
for _r in csv.DictReader(open(_dt, encoding='utf-8'), delimiter='	') if os.path.exists(_dt) else []:
    _f = os.path.join(harvest, 'events', 'dungeons', _r['thread id'] + '.html')
    _w = re.findall(r'https://web\.archive\.org/\S+', _r['saved locally'])
    if os.path.exists(_f) and _r['thread id'] not in pages: pages[_r['thread id']].append((1, _f, _w[0] if _w else ''))
# threads saved whole or in part by other research, page by page as <folder>/p<n>.html: Lilgatester's 6-slot belt
# (560681); Nichi's level 60 Slayerdroid (371994: pages 1, 5 and 6 only, from the 2025, 2013 and 2016 copies; the 2006
# copies of pages 2-4 are forum error pages); 16.0's green grass (412347 whole; 412357 page 1 of 10) and AO-Universe's
# recruiting thread (411508, page 1 of 3, the only page saved), and the January 2011 GM incident's threads (585947, the
# forum copy of Friday with Means of 7 Jan 2011, all 7 pages; 585852, whole), and Funcom's leadership changes, whole
# (harvest/events/staff: Silirrion as game director 484060, Pharamond as community manager 501572, Silirrion to Means
# 537176, Means to Lindelu 595958 and 595960, Genele and Macrosun leaving 612052, Odonoptera as community manager
# 615254, Kintaii's farewell 601510), from the 2025 copies; and DoctorSmooth's level 1 Cure for Baldness (harvest/events/twink/496417, whole); then the other threads the timeline's own pages
# linked on the Wayback Machine (owner, 5 Dec 2026: link our own copy): Dredd's recipe, IronCircle and Stexer threads (twink),
# the milestones list, the Fixer PvP thread and the Sector 42 raid thread (players), the Collector's confirmed loot (collector), and the
# threads Funcom's notes link (funcomlinks: 17.0.2's link to Silirrion's update of 3 January 2007 added 8 Dec 2026)
EXTRA = {'560681': ('events/belt/pages', 'https://web.archive.org/web/20190915202838/http://forums.anarchy-online.com/showthread.php?560681-Level-1-Trader-Lilgatester'),
         '371994': ('events/slayer/pages', 'https://web.archive.org/web/2025/https://forums-archive.anarchy-online.com/showthread.php?371994-For-those-who-said-it-was-impossible'),
         '412347': ('events/grass/412347', 'https://web.archive.org/web/20250603015600/https://forums-archive.anarchy-online.com/showthread.php?412347-Dear-FC-you-ve-gimped-the-deserts-(weird-tile-coloring-problem)'),
         '412357': ('events/grass/412357', 'https://web.archive.org/web/20250604014926/https://forums-archive.anarchy-online.com/showthread.php?412357-Feedback-Thread-Ground-Textures-Upgade'),
         '411508': ('events/aou/411508', 'https://web.archive.org/web/20250518123037/https://forums-archive.anarchy-online.com/showthread.php?411508-Project-AO-Universe!'),
         '585947': ('events/gm2011/585947', 'https://web.archive.org/web/20250527081759/https://forums-archive.anarchy-online.com/showthread.php?585947-Friday-with-Means-January-7th-2011-Unplanned-But-Exciting-Event'),
         '585852': ('events/gm2011/585852', 'https://web.archive.org/web/20250530091301/https://forums-archive.anarchy-online.com/showthread.php?585852-Can-t-attack-anything-since-hack-action'),
         '484060': ('events/staff/484060', 'https://web.archive.org/web/20250529152955/https://forums-archive.anarchy-online.com/showthread.php?484060-New-Game-Director-for-Anarchy-Online'),
         '501572': ('events/staff/501572', 'https://web.archive.org/web/20250529180332/https://forums-archive.anarchy-online.com/showthread.php?501572-A-New-Community-Manager-Approaches!'),
         '537176': ('events/staff/537176', 'https://web.archive.org/web/20250601062454/https://forums-archive.anarchy-online.com/showthread.php?537176-Letter-from-the-Game-Director-%C2%96-Passing-on-the-torch'),
         '595958': ('events/staff/595958', 'https://web.archive.org/web/20250823020759/https://forums-archive.anarchy-online.com/showthread.php?595958-Letter-from-the-Game-Director-December-16th-2011-Passing-the-Torch'),
         '595960': ('events/staff/595960', 'https://web.archive.org/web/20250530091126/https://forums-archive.anarchy-online.com/showthread.php?595960-Letter-from-the-game-director-Hi-guys!'),
         '612052': ('events/staff/612052', 'https://web.archive.org/web/20250816040808/https://forums-archive.anarchy-online.com/showthread.php?612052-Important-Community-Announcement'),
         '615254': ('events/staff/615254', 'https://web.archive.org/web/20250527222440/https://forums-archive.anarchy-online.com/showthread.php?615254-Welcome-our-new-Community-Manager!'),
         '601510': ('events/staff/601510', 'https://web.archive.org/web/20250529170347/https://forums-archive.anarchy-online.com/showthread.php?601510-Hanging-Up-the-Hat-Goodbye-from-Kintaii'),
         '496417': ('events/twink/496417', 'https://web.archive.org/web/20250530051656/https://forums-archive.anarchy-online.com/showthread.php?496417-Cure-for-Baldness-on-level-1-Doc-quot-DoctorSmooth-quot'),
         '440968': ('events/twink/440968', 'https://web.archive.org/web/20251021173727/https://forums-archive.anarchy-online.com/showthread.php?440968-Twinking-Cure-for-Baldness-on-with-36-PharmaTech'),
         '495576': ('events/twink/495576', 'https://web.archive.org/web/20251021173801/https://forums-archive.anarchy-online.com/showthread.php?495576-GTA-on-level-7-doc-quot-IronCircle-quot'),
         '496846': ('events/twink/496846', 'https://web.archive.org/web/20240722132923/https://forums-archive.anarchy-online.com/showthread.php?496846-Level-1-Trader-quot-Stexer-quot-vs-Abmouth'),
         '607802': ('events/players/607802', 'https://web.archive.org/web/20250818144059/http://forums-archive.anarchy-online.com/showthread.php?607802-Anarchy-Online-Milestones'),
         '405200': ('events/players/405200', 'https://web.archive.org/web/20240722145445/https://forums-archive.anarchy-online.com/showthread.php?405200-Opifex-or-Solitus-fixers-in-PvP'),
         '463522': ('events/players/463522', 'https://web.archive.org/web/20160411102605/http://forums.anarchy-online.com/showthread.php?463522-Sector-42-Psycho-Raid-O-thon-2006'),
         '447377': ('events/funcomlinks/447377', 'https://web.archive.org/web/20060615154802/http://forums.anarchy-online.com/showthread.php?t=447377'),
         '447381': ('events/funcomlinks/447381', 'https://web.archive.org/web/20060615154816/http://forums.anarchy-online.com/showthread.php?t=447381'),
         '447385': ('events/funcomlinks/447385', 'https://web.archive.org/web/20060615154751/http://forums.anarchy-online.com/showthread.php?t=447385'),
         '449582': ('events/funcomlinks/449582', 'https://web.archive.org/web/20250608130902/https://forums-archive.anarchy-online.com/showthread.php?449582-Omni-Tek-Press-Release-Operational-Update-on-Situation-in-Borealis'),
         '449583': ('events/funcomlinks/449583', 'https://web.archive.org/web/20250602003456/https://forums-archive.anarchy-online.com/showthread.php?449583-Omni-Tek-Operational-Directive-Increased-Unionist-activity-in-4-Holes'),
         '473750': ('events/funcomlinks/473750', 'https://web.archive.org/web/20190904204004/http://forums-archive.anarchy-online.com/showthread.php?473750-Lost-Eden-FAQ-1-Using-the-New-Research-System-and-GUI'),
         '473758': ('events/funcomlinks/473758', 'https://web.archive.org/web/20061218043123/http://forums.anarchy-online.com/showthread.php?t=473758'),
         '473765': ('events/funcomlinks/473765', 'https://web.archive.org/web/20070125052642/http://forums.anarchy-online.com/showthread.php?t=473765'),
         '473768': ('events/funcomlinks/473768', 'https://web.archive.org/web/20070125052718/http://forums.anarchy-online.com/showthread.php?t=473768'),
         '473772': ('events/funcomlinks/473772', 'https://web.archive.org/web/20061218044008/http://forums.anarchy-online.com/showthread.php?t=473772'),
         '473775': ('events/funcomlinks/473775', 'https://web.archive.org/web/20070125052630/http://forums.anarchy-online.com/showthread.php?t=473775'),
         '473814': ('events/funcomlinks/473814', 'https://web.archive.org/web/20070125052729/http://forums.anarchy-online.com/showthread.php?t=473814'),
         '477415': ('events/funcomlinks/477415', 'https://web.archive.org/web/20070114042754/http://forums.anarchy-online.com/showthread.php?t=477415'),
         '574836': ('events/collector/574836', 'https://web.archive.org/web/20250530084214/https://forums-archive.anarchy-online.com/showthread.php?574836-Confirmed-Collector-Loot')}
for tid, (folder, wb) in EXTRA.items():
    d = os.path.join(harvest, folder)
    for f in os.listdir(d) if os.path.isdir(d) and tid not in pages else []:
        m = re.fullmatch(r'p(\d+)\.html', f)
        if m: pages[tid].append((int(m.group(1)), os.path.join(d, f), wb if m.group(1) == '1' else ''))
# The Beast's first kill, "Ding dong, The Beast is dead!" (276308): pages 2-15 saved from the 2025 archive (the newer
# layout), page 1 only in a 2004 Wayback copy (the old 2004 layout, read by old_posts below)
beast = os.path.join(harvest, 'events', 'beast')
OLD_FIRST = {}
if os.path.isdir(beast):
    OLD_FIRST['276308'] = (os.path.join(beast, 'beast_2004.html'),
                           'https://web.archive.org/web/20040617100719/http://forums.anarchy-online.com/showthread.php?threadid=276308')
    for f in ['arc_p2_0.html'] + [f'pages/{x}' for x in os.listdir(os.path.join(beast, 'pages'))]:
        m = re.search(r'Page (\d+)</title>', read_page(os.path.join(beast, f))) or \
            re.search(r'- Page (\d+)', read_page(os.path.join(beast, f)))
        if m: pages['276308'].append((int(m.group(1)), os.path.join(beast, f), ''))
topics = {}
for d in ('funcomforum', 'announcements'):
    folder = os.path.join(harvest, d, 'topics')
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        if f.endswith('.json'): topics.setdefault(f[:-5], os.path.join(folder, f))

# ---------- reading a thread ----------
POST = re.compile(r'<li class="postbit[^"]*" id="post_(\d+)">(.*?)</li>\s*(?=<li class="postbit|</ol>)', re.S)
def when(s):
    m = re.match(r'(\w{3})\w* (\d+)\w*, (\d{4}),?\s*(\d\d:\d\d)', s)
    try: return datetime.strptime(f'{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}', '%b %d %Y %H:%M').strftime('%Y-%m-%d %H:%M') if m else s
    except ValueError: return s
def old_posts(s):
    """Posts from a page in the forum's 2004 layout: <a name="post<id>">, author in <b>, title in the next small font,
    the message up to the signature line or the report link, the date in the row below."""
    out = []
    for pid, p in re.findall(r'<a name="post(\d+)"></a>(.*?)(?=<a name="post\d+"></a>|$)', s, re.S):
        a = re.search(r'<b>(.*?)</b>', p, re.S)
        ut = re.search(r'</b></font><br>\s*<font[^>]*size="1"[^>]*>(.*?)</font>', p, re.S)
        b = re.search(r'valign="top">\s*<font[^>]*>\s*<b>.*?</b></font>(.*?)(?:<p><p><font[^>]*>__________________|<p align="right">)', p, re.S)
        dd = re.search(r'alt="Old Post">\s*(.*?)<font color="#FFFFFF">(.*?)</font>', p, re.S)
        if b: out.append(dict(a=plain(a.group(1)) if a else '?', ut=plain(ut.group(1)) if ut else '',
                             d=when(plain(dd.group(1)) + ' ' + plain(dd.group(2))) if dd else '', h=b.group(1).strip(), pid=pid, av=avatar_of(p)))
    return out
# a poster's avatar, by its file name in the forum's images/avatars/ (the same file names from 2001 to the 2025 archive)
def avatar_of(p):
    m = re.search(r'<img[^>]*src="[^"]*?/images/avatars/([\w.-]+)"[^>]*alt="[^"]*Avatar"', p) or re.search(r'src="[^"]*?/images/avatars/([\w.-]+)"', p)
    return m.group(1).lower() if m else ''
def mid_posts(s):
    """Posts from a page in the forum's 2008-2014 layout (copies saved then): <!-- post #<id> --> blocks, the author in
    "bigusername", the title in the first smallfont, the date after the post anchor, the message in post_message_<id>."""
    out = []
    for pid, p in re.findall(r'<!-- post #(\d+) -->(.*?)<!-- / post #\1 -->', s, re.S):
        a = re.search(r'class="bigusername"[^>]*>(.*?)</a>', p, re.S)
        ut = re.search(r'</script>\s*</div>\s*<div class="smallfont">(.*?)</div>', p, re.S)
        dd = (re.search(r'<!-- status icon and date -->.*?</a>\s*(.*?)\s*<!--', p, re.S)            # 2005 (vBulletin 3.0)
              or re.search(r'<a name="post\d+">.*?</a>\s*(.*?)\s*<!--', p, re.S))
        b = (re.search(r'<div id="post_message_\d+">(.*?)</div>\s*<!-- / message -->', p, re.S)
             or re.search(r'<!-- message -->\s*<div>(.*?)</div>\s*<!-- / message -->', p, re.S))  # 2005: no id on the message
        if b: out.append(dict(a=plain(a.group(1)) if a else '?', ut=plain(ut.group(1)) if ut else '',
                             d=when(plain(dd.group(1))) if dd else '', h=b.group(1).strip(), pid=pid, av=avatar_of(p)))
    return out
# A thread whose only copy may stop short, though it shows no missing page: said under its last page (code review of #31)
LATER_GAPS = {'477415': "The only saved copy is from 14 January 2007, two days after the last post here; any later replies weren't saved."}
def later_thread(tid):
    t = dict(title='', board='', original='', posts=[])
    seen = set()
    if tid in OLD_FIRST:
        s = read_page(OLD_FIRST[tid][0])
        tt = re.search(r'<title>(.*?)</title>', s, re.S)
        t['title'] = re.sub(r'^Anarchy Online Bulletin Board - ', '', html.unescape(tt.group(1)).strip()) if tt else ''
        bb = re.findall(r'forumdisplay\.php\?[^"]*forumid=\d+[^"]*">([^<]+)</a>', s)
        t['board'], t['original'] = (html.unescape(bb[-1]) if bb else ''), OLD_FIRST[tid][1]
        for p in old_posts(s): seen.add(p['pid']); t['posts'].append(p)
    for n, path, wb in sorted(set(pages.get(tid, [])), key=lambda x: x[0]):
        s = read_page(path)
        if n == 1:
            t['original'] = t['original'] or wb
            tt = re.search(r'<title>(.*?)</title>', s, re.S)
            t['title'] = t['title'] or (re.sub(r'\s*-\s*Anarchy Online Bulletin Board\s*$', '', html.unescape(tt.group(1)).strip()) if tt else '')
            bb = (re.findall(r'class="navbit"><a href="forumdisplay\.php\?\d+-[^"]*">([^<]*)</a>', s)
                  or re.findall(r'<span class="navbar">&gt; <a href="forumdisplay\.php\?[^"]*f=\d+"[^>]*>([^<]*)</a>', s))
            t['board'] = t['board'] or (html.unescape(bb[-1]) if bb else '')
            pt = re.search(r'Page 1 of (\d+)', s)
            t['pages_total'] = int(pt.group(1)) if pt else 0      # the forum's own page count
            rp = re.search(r'Results 1 to (\d+) of \d+', s)       # its posts per page, for a thread missing middle pages
            t['per_page'] = int(rp.group(1)) if rp else 0
        if '<!-- post #' in s and not POST.search(s):          # a copy saved in 2008-2014, the forum's layout then
            for p in mid_posts(s):
                if p['pid'] not in seen: seen.add(p['pid']); t['posts'].append(dict(p, pg=n))
            continue
        for pid, p in POST.findall(s):
            if pid in seen: continue
            seen.add(pid)
            a = re.search(r'<a class="username[^"]*"[^>]*>(?:\s*<[^>]+>)*\s*([^<]+)', p)
            ut = re.search(r'class="usertitle"[^>]*>(.*?)</span>', p, re.S)
            dd = re.search(r'class="date"[^>]*>(.*?)</span>\s*</span>', p, re.S) or re.search(r'class="date"[^>]*>(.*?)</span>', p, re.S)
            b = re.search(r'<blockquote class="postcontent restore[^"]*">(.*?)</blockquote>', p, re.S)
            if b: t['posts'].append(dict(a=plain(a.group(1)) if a else '?', ut=plain(ut.group(1)) if ut else '',
                                         d=when(plain(dd.group(1))) if dd else '', h=b.group(1), pid=pid, av=avatar_of(p), pg=n))
    if tid in LATER_GAPS: t['notes'], t['partial'] = [LATER_GAPS[tid]], True
    return t
def page_gaps(t):
    """For a thread whose saved pages skip some in the middle (371994: pages 1, 5 and 6 of 6), each post's number on the
    forum and the runs of pages not saved; None for every other thread, which keeps counting its posts from 1 (code
    review of #4, 3 Dec 2026: "the first 59 of 119" numbered straight across the missing pages 2-4)."""
    pp, ps = t.get('per_page', 0), t['posts']
    pgs = sorted({p.get('pg') for p in ps if p.get('pg')})
    # only when every post knows its page, the page size is known, and the pages saved don't simply run 1, 2, 3...
    if not pp or not pgs or any(not p.get('pg') for p in ps) or pgs == list(range(1, len(pgs) + 1)):
        return None
    nums, k = [], collections.Counter()
    for p in ps:
        k[p['pg']] += 1
        nums.append((p['pg'] - 1) * pp + k[p['pg']])
    total_pages = max(t.get('pages_total', 0), pgs[-1])
    missing = [x for x in range(1, total_pages + 1) if x not in pgs]
    runs = []
    for x in missing:
        if runs and runs[-1][1] == x - 1: runs[-1][1] = x
        else: runs.append([x, x])
    return dict(nums=nums, pages=pgs, runs=runs, per_page=pp, total_pages=total_pages)
def and_list(xs): return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
def page_run(a, b): return f'page {a}' if a == b else f'pages {a}–{b}'
def funcom_thread(tid, slug):
    t = dict(title='', board='forums.funcom.com', original=f'https://forums.funcom.com/t/{slug or "-"}/{tid}', posts=[])
    if tid not in topics: return t
    j = json.load(open(topics[tid], encoding='utf-8'))
    t['title'] = j.get('title', '')
    # its links and pictures are root-relative (/uploads/..., /c/...): to forums.funcom.com
    absol = lambda h: re.sub(r'(href|src)="/(?!/)', r'\1="https://forums.funcom.com/', h or '')
    t['posts'] = [dict(a=x.get('username', '?'), ut='', d=(x.get('created_at') or '')[:16].replace('T', ' '), h=absol(x.get('cooked', '')), pid=f"{tid}-{x.get('post_number')}")
                  for x in (j.get('post_stream') or {}).get('posts') or [] if x.get('post_type') != 3 and (x.get('cooked') or '').strip()]
    return t

# Item links go to auno.org, as in the forum archive (anarchaeology-forums/tools/ExtractForum.cs, ItemLink): every AO
# item database named items by the game's item ID, as auno.org still does, so a link becomes auno's page for that item
# (with its quality level when the link gave one), and a search by name becomes an auno search. Besides the archive's
# 2001-03 databases (AODB / Anarchy Mainframe, antiguardians.org, HackersQuest, auno's older addresses), threads from 2004
# on link Anarchy Mainframe's later addresses, xyphos.com, aodb.us and aoitems.com.
ITEMDB = re.compile(r'^https?://(?:www\.)?(?:aodb\.info|aomainframe\.(?:info|com|net)|64\.106\.154\.149|v020u46eff\.maximumasp\.com|'
                    r'antiguardians\.org|(?:ao\.)?hackersquest\.(?:org|com)|auno\.org|aoitems\.com|xyphos\.com|aodb\.us)\.?(?::\d+)?/'
                    r'(?:AODB/|ao/)?(?:showitem\.aspx?|search\.aspx?|itemdb\.php|show\.php3?|db\.php|aodb\.php|index\.php)\?(?P<query>[^#]*)', re.I)
AOITEMS = re.compile(r'^https?://(?:www\.|tl\.)?aoitems\.com/item/(\d+)(?:/|$)', re.I)
# Characters' pages on Funcom's site go to people.anarchy-online.com, as in the forum archive (ExtractForum.cs): all servers
# are dimension 5 there. A Wayback copy of one is left alone.
CHARACTER = re.compile(r'^https?://(?:www\.|community\.|people\.)?anarchy-?online\.com\.?(?::\d+)?/character/bio/d/\d+/name/([^/?#"]+)', re.I)
def item_link(url):
    m = CHARACTER.match(url)
    if m: return f'https://people.anarchy-online.com/character/bio/d/5/name/{m.group(1)}'
    url = re.sub(r'^https?://web\.archive\.org/web/\d+[a-z_]*/', '', url)      # a Wayback copy of the link
    m = AOITEMS.match(url)
    if m: return f'https://auno.org/ao/db.php?id={m.group(1)}'
    m = re.match(r'^https?://(?:www\.|tl\.)?aoitems\.com/search/name:([^/]+)/', url, re.I)       # aoitems' name searches
    if m: return 'https://auno.org/ao/db.php?cmd=search&name=' + urllib.parse.quote_plus(urllib.parse.unquote_plus(m.group(1)).strip())
    m = ITEMDB.match(url)
    if not m: return None
    q = {}
    for kv in re.split(r'[&;]', m.group('query')):
        if '=' in kv: q.setdefault(kv.split('=', 1)[0].lower(), kv.split('=', 1)[1])
    search = q.get('cmd') == 'search' or 'search.asp' in url.lower()
    iid = q.get('aoid') or q.get('lowid') or q.get('id')
    if not search and iid and iid.isdigit():
        return f'https://auno.org/ao/db.php?id={iid}' + (f'&ql={q["ql"]}' if q.get('ql', '').isdigit() else '')
    name = q.get('itemname') or q.get('iname') or (q.get('name') if search else None)
    plain_name = urllib.parse.unquote_plus(name).strip() if name else ''
    return 'https://auno.org/ao/db.php?cmd=search&name=' + urllib.parse.quote_plus(plain_name) if plain_name else None
# What a post may hold: post_html.py, which reads it as a browser would and writes every allowed tag again
import post_html
def smiley(f):          # the forum's smilies, from its own copies (forum_skin.install)
    for d in ('smilies', 'archive/smilies'):
        if os.path.exists(os.path.join(site, 'forum', 'img', *d.split('/'), f)): return f'../forum/img/{d}/{f}'
def clean(h): return post_html.sanitize(h, smiley, item_link)
def nice(d):
    for f, o in (('%Y-%m-%d %H:%M', '%#d %B %Y, %H:%M' if os.name == 'nt' else '%-d %B %Y, %H:%M'), ('%Y-%m-%d', '%#d %B %Y' if os.name == 'nt' else '%-d %B %Y')):
        try: return datetime.strptime(d[:len(datetime.now().strftime(f))], f).strftime(o)
        except ValueError: pass
    return d

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&display=swap">')
PER_PAGE = 100          # posts per page: the longest threads run to 800+ posts
def pager(key, n, cur):
    if n <= 1: return ''
    return ('<nav class="pages">Page ' + ' '.join(f'<b>{i}</b>' if i == cur else f'<a href="{key}{"" if i == 1 else f"-{i}"}.html">{i}</a>'
                                         for i in range(1, n + 1)) + '</nav>')
# a saved copy for threads read from files that didn't record where they came from (the 18.7 rebalance threads in
# HARVEST/events/rebalance; content audit, 1 Dec 2026): HARVEST/inventory/thread_originals.tsv, looked up in the
# Wayback Machine's capture listing
_to = os.path.join(harvest, 'inventory', 'thread_originals.tsv')
ORIGINALS = {r['thread']: r['saved copy'] for r in csv.DictReader(open(_to, encoding='utf-8'), delimiter='	')} if os.path.exists(_to) else {}
# notes the site adds after a post (owner, 1 Dec 2026: the surviving screenshot of the first Beast kill, after the post
# that linked its gallery): HARVEST/inventory/thread_notes.tsv, by post id; marked as added, never part of the post
_tn = os.path.join(harvest, 'inventory', 'thread_notes.tsv')
THREAD_NOTES = {r['post']: r for r in csv.DictReader(open(_tn, encoding='utf-8'), delimiter='\t')} if os.path.exists(_tn) else {}
def added_note(pid):
    r = THREAD_NOTES.get(str(pid or ''))
    if not r: return ''
    img = (f'<a href="{esc(r["link"])}"><img src="{esc(r["image"])}" alt="{esc(r["image_alt"])}" loading="lazy"></a>'
           if r.get('image') else '')
    more = f'<p><a href="{esc(r["link"])}">{esc(r["link_text"])}</a></p>' if r.get('link') else ''
    return f'<aside class="added"><p class="by">Added by Anarchaeology</p><p>{esc(r["note"])}</p>{img}{more}</aside>'
# the events each thread is about (HARVEST/inventory/event_threads.tsv), by its page key, for the bar above its first post
def ev_slug(m): return re.sub(r'[^a-z0-9]+', '-', m.lower()).strip('-')[:60].rstrip('-')        # as build_site.py
EVENT_OF = collections.defaultdict(list)
for _r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'event_threads.tsv'), encoding='utf-8'), delimiter='	', quoting=csv.QUOTE_NONE):
    _k = ('O' if _r['started'].lstrip('~') < '2004' else 'N' if 'forums.funcom.com' in _r['saved copy'] else 'F') + _r['thread']
    if _r['event'] not in EVENT_OF[_k]: EVENT_OF[_k].append(_r['event'])
# The Timeline forum's two boards (owner, 2 Dec 2026): the forum threads the timeline links, and Funcom's own articles
BOARDS = {'threads': ('Patch and event threads', "The forum threads linked by the timeline, from Funcom's forums of 2001 to 2023."),
          'articles': ("Funcom's letters and articles", "Funcom's own columns and news: letters from the game director, Friday with Means, monthly updates and more.")}
# (with them the 2002-03 developer letters that were forum threads, hosted as O pages: LETTER_KEYS, filled from
# OLD_LETTERS below; code review of #42)
LETTER_KEYS = set()
def board_of(key): return 'articles' if key[:1] in 'AL' or key in LETTER_KEYS else 'threads'
def info(key, board, title, by, started, posts, versions, pages_n):
    """What the thread lists read from a thread's page (forum_lists.py), and Pagefind's filters for search."""
    j = json.dumps(dict(key=key, board=board, title=title, by=by, started=started, posts=posts, versions=versions, pages=pages_n), ensure_ascii=False)
    return f'<script type="application/json" id="tf-info">{j.replace("<", "\\u003c")}</script>'
def filters(board, started):
    return (f'<span data-pagefind-filter="board:{esc(BOARDS[board][0])}" hidden></span>'
            + (f'<span data-pagefind-filter="year:{esc(started[:4])}" hidden></span>' if started[:4].isdigit() else ''))
def crumbs(board, title):
    return [('Timeline forum', '../forum/index.html'), (BOARDS[board][0], f'../forum/{board}.html'), (title, None)]
POST_PAGES = {}       # page name: [[post id, its page on the forum]], for links to an original's page N (build_site.py)
def capsule(t, versions, key, cur=1, n=1, total=0):
    if cur == 1 and any(p.get('pg') for p in t['posts']): POST_PAGES[key] = [[p['pid'], p['pg']] for p in t['posts'] if p.get('pid') and p.get('pg')]
    t = dict(t, original=t['original'] or ORIGINALS.get(key[1:], ''))
    board = board_of(key)
    vs = ' '.join(f'<a href="../v/{esc(v)}.html">{esc(v)}</a>' for v in versions)
    # a thread saved only in part says so: "113 posts, the first 20 saved"
    n_ = len(t['posts']); posts_word = lambda k: f'{k} post' + ('' if k == 1 else 's')
    saved_pages = len({x[0] for x in pages.get(key[1:], [])}) if key.startswith('F') else 0
    gaps = page_gaps(t)
    count = (f'{total} posts, {n_} saved' if gaps and total > n_ else
             f'{total} posts, the first {n_} saved' if total > n_ else
             f'{posts_word(n_)} saved, page 1 of {t["pages_total"]}' if t.get('pages_total', 0) > max(1, saved_pages) and saved_pages == 1 else posts_word(n_))
    started = t['posts'][0]['d']
    # No line under the title (owner, 2 Dec 2026: "super distracting"): the date is the first post's, the count is in the
    # list. Where it came from goes under the posts, in the forum archive's words ("The saved copy (Funcom's forum
    # archive, saved by the Wayback Machine in 2025)"), with the part saved if not all was, and its versions.
    o = t['original']
    ts = re.search(r'web\.archive\.org/web/(\d{4})', o or '')
    where = ("Funcom's forum archive" if 'forums-archive.' in (o or '') else "Funcom's forum")
    src = (f'<a href="{esc(o)}">The saved copy</a> ({where}, saved by the Wayback Machine in {ts.group(1)})' if ts else
           f'<a href="{esc(o)}">The original</a> ({where})' if o else '')
    if gaps:     # "Only pages 1, 5 and 6 of its 6 were saved: posts 1–20 and 81–119."
        spans, i = [], 0
        while i < len(gaps['nums']):
            j = i
            while j + 1 < len(gaps['nums']) and gaps['nums'][j + 1] == gaps['nums'][j] + 1: j += 1
            spans.append(f'{gaps["nums"][i]}–{gaps["nums"][j]}' if j > i else f'{gaps["nums"][i]}'); i = j + 1
    part = (f'Only page{"s" if len(gaps["pages"]) > 1 else ""} {and_list([str(x) for x in gaps["pages"]])} of its {gaps["total_pages"]} '
            f'{"were" if len(gaps["pages"]) > 1 else "was"} saved: post{"s" if len(t["posts"]) > 1 else ""} {and_list(spans)}. ' if gaps else
            f'Only the first {n_} of its {total} posts were saved. ' if total > n_ else
            f'Only page 1 of its {t["pages_total"]} was saved. ' if t.get('pages_total', 0) > max(1, saved_pages) and saved_pages == 1 else '')
    if t.get('notes') and cur == n: part += ' '.join(t['notes']) + ' '
    foot = part + src
    # the bar above the first post, where the forum had "Thread Tools · Display Modes": the versions it is about on
    # the timeline (owner, 2 Dec 2026); the title only in the breadcrumbs and in the posts' own titles, as on the forum
    # and the events it is about (owner, 2 Dec 2026)
    # an event to its note on the events page, as a version goes to its page: the note says why the thread matters
    # (owner, 6 Dec 2026; it went to the event's row on the timeline)
    evs = ' · '.join(f'<a href="../events.html#{ev_slug(m)}">{esc(m)}</a>' for m in EVENT_OF.get(key, []))
    on = ' · '.join(x for x in (vs, evs) if x)
    bar = f'<div class="thead smallfont tf-bar">On the timeline: {on}</div>' if on else ''
    foot = f'<p class="smallfont tf-source">{foot}</p>' if foot else ''
    first = (cur - 1) * PER_PAGE
    # each post keeps its forum id as an anchor (p<id>), so an event can point at one post: t/F610384-5.html#p6177530
    # a thread missing middle pages numbers each post as the forum did, with a line where pages are missing
    def gap_before(i):
        if not gaps or i == 0: return ''
        a, b = t['posts'][i - 1]['pg'], t['posts'][i]['pg']
        if b <= a + 1: return ''
        pp = gaps['per_page']
        return (f'<div class="thead smallfont tf-gap" data-pagefind-ignore style="padding:4px 6px;margin:6px 0">'
                f'{page_run(a + 1, b - 1).capitalize()} (posts {a * pp + 1}–{(b - 1) * pp}) {"was" if b - a == 2 else "were"} not saved.</div>')
    posts = ''.join(gap_before(first + i)
                    + S.post(gaps['nums'][first + i] if gaps else first + i + 1, p['a'], p['ut'], nice(p['d']), clean(p['h']), p.get('pid', ''),
                             p.get('av', '') if S.has_avatar(site, p.get('av', '')) else '', '../', p.get('t', ''))
                    + added_note(p.get('pid'))
                    for i, p in enumerate(t['posts'][first:first + PER_PAGE]))
    posts = post_html.repair(posts)        # a quoted emoji lost here and whole in another saved page's post
    body = (S.pager(key, n, cur) + f'<div data-pagefind-body>{filters(board, started)}'
            f'<h2 hidden data-pagefind-meta="title">{esc(t["title"])}{f" (page {cur})" if cur > 1 else ""}</h2>{bar}{posts}</div>' + S.pager(key, n, cur) + foot)
    # a shared link's card: who started it, when, how many replies (owner, 3 Dec 2026: facts, never the post's words).
    # A thread not saved whole, with no count of its own (only page 1 of several, the archive's lost pages or later
    # replies), says how many posts were saved instead (owner, 3 Dec 2026, after the code review of #3)
    replies = max(total, n_) - 1
    unknown = total <= n_ and (t.get('partial') or (t.get('pages_total', 0) > max(1, saved_pages) and saved_pages == 1))
    card = (f"Started by {t['posts'][0]['a']} on {nice(started[:10])}, "
            + (('1 post' if n_ == 1 else f'{n_:,} posts') + ' saved' if unknown else
               'no replies' if replies < 1 else '1 reply' if replies == 1 else f'{replies:,} replies')
            + ". From Funcom's Anarchy Online forums, linked from the Timeline.")
    return S.page(t["title"], "../", crumbs(board, t["title"]), body, thread=True, desc=card, head_extra=
                  info(key, board, t['title'], t['posts'][0]['a'], started, max(total, n_), versions, n))

# ---------- the 2001-03 threads, copied from the forum archive (owner, 2 Dec 2026: the Timeline forum holds them too) ----------
# The archive's build input (ao_forum_harvest/threads.jsonl.gz, read back from the published archive) has each thread's
# posts with its own placeholders: "@img/" (the archive's images), "@t:<key>" (a thread), "@p:<id>" (a post). Here a
# thread or post we copy links to our copy, one only the archive has links there, one neither has loses the link.
import gzip
ARCHIVE_POSTS_PER_PAGE = 20          # the archive's own pages (BuildForum.cs PostsPerPage), for its post anchors
_tj = os.path.join(harvest, '..', '..', 'ao_forum_harvest', 'threads.jsonl.gz')
# (the 2001 beta forum's threads, the archive's l pages, number their posts on their own: ARCHIVE_POST_L)
ARCHIVE, ARCHIVE_POST, ARCHIVE_POST_L = {}, {}, {}
_ad = os.path.join(harvest, '..', '..', 'anarchaeology-forums', 'thread')
archive_threads = {f[:-5] for f in os.listdir(_ad) if f.endswith('.html') and '-' not in f} if os.path.isdir(_ad) else set()
def load_archive(want):
    if not os.path.exists(_tj): return
    with gzip.open(_tj, 'rt', encoding='utf-8') as f:
        for l in f:
            j = json.loads(l)
            k = j['key']
            for i, p_ in enumerate(j['posts']):
                if p_.get('pid'): (ARCHIVE_POST_L if k.startswith('l') else ARCHIVE_POST)[str(p_['pid'])] = (k, i)
            if k in want: ARCHIVE[k] = j
def archive_file(k, page): return f'{k}.html' if page <= 1 else f'{k}-{page}.html'
def archive_thread(k, hosted):
    """A 2001-03 thread from the archive's data, as later_thread gives a thread."""
    j = ARCHIVE[k]
    def res(m):
        attr, what = m.group(1), m.group(2)
        if what == 'img/': return f'{attr}="../forum/img/archive/'
        if what.startswith('t:'):
            t_ = what[2:]
            if t_ in hosted: return f'{attr}="O{t_}.html'
            if t_ in archive_threads: return f'{attr}="https://anarchaeology.github.io/forums/thread/{t_}.html'
            return f'{attr}="@gone'
        pid = what[2:]
        at = (ARCHIVE_POST_L if k.startswith('l') else ARCHIVE_POST).get(pid)      # a post of the same forum (code review of #43)
        if at and at[0] in hosted: return f'{attr}="O{archive_file(at[0], at[1] // PER_PAGE + 1)}#p{pid}'
        if at: return f'{attr}="https://anarchaeology.github.io/forums/thread/{archive_file(at[0], at[1] // ARCHIVE_POSTS_PER_PAGE + 1)}#post{pid}'
        return f'{attr}="@gone'
    def body(h):
        # the gallery moved to /photos/ (3 Dec 2026); a read-out of the archive from before then links its old place
        h = h.replace('https://anarchaeology.github.io/#', 'https://anarchaeology.github.io/photos/#')
        h = re.sub(r'(href|src)="@(img/|t:[^"]+|p:\d+)', res, h)
        return re.sub(r'<a href="@gone[^"]*">(.*?)</a>', r'\1', h, flags=re.S)
    posts = [dict(a=p_.get('a', '?'), ut=p_.get('ut', ''), d=p_.get('d', ''), h=body(p_.get('h', '')), pid=str(p_.get('pid') or ''),
                  av=(p_.get('av') or '').lower(), t=p_.get('t', '')) for p_ in j['posts']]
    # what of the thread isn't here, in the archive's words (BuildForum.cs)
    gap, later, notes = j.get('gapAfter') or 0, j.get('later') or 0, []
    if gap: notes.append("The last page of this thread wasn't saved." if gap == 1 else f"The last {gap} pages of this thread weren't saved.")
    if later: notes.append(f"This thread continued after 2003; its {later:,} later {'reply isn' if later == 1 else 'replies aren'}'t part of this archive.")
    return dict(title=j.get('title', ''), board=j.get('board', ''), original=j.get('saved', ''), posts=posts, notes=notes,
                partial=bool(gap or later or any('gap' in p_ for p_ in j['posts'])))
# ---------- the threads, by version ----------
slugs = {}
for l in open(os.path.join(harvest, 'funcom_presort.tsv'), encoding='utf-8'):
    if not l.startswith('#'):
        r = l.rstrip('\n').split('\t')
        if len(r) > 8: slugs[r[0]] = r[8]
out_t = os.path.join(site, 't')
os.makedirs(out_t, exist_ok=True)
print('Timeline forum: graphics and', S.install(harvest, site), 'avatars')
for _f in os.listdir(out_t):       # its own thread pages (F, N, O) are rebuilt; the A pages (news here, letters from dev_letters.py) are rewritten in place
    if _f[0] in 'FNO': os.remove(os.path.join(out_t, _f))
version_pages = {f[:-5] for f in os.listdir(os.path.join(site, 'v'))} if os.path.isdir(os.path.join(site, 'v')) else set()
if not version_pages: sys.exit('thread_links.py: no version pages in SITE/v to place threads on; run build_site.py first (or build_all.py)')
links, counts = collections.defaultdict(list), collections.Counter()
# the numbers with no page that build_site.py moves to the page covering them (a series name to its live release, a test
# build to its version), from inventory/public_lines.tsv as it reads them
MOVED = {}
for _r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'public_lines.tsv'), encoding='utf-8'), delimiter='\t'):
    if _r['show'].startswith('under:'): MOVED[_r['version']] = _r['show'][6:]
    elif _r['show'].startswith('on:'): MOVED[_r['version']] = _r['show'][3:]       # a number never live: its line's page
    elif _r['show'] == 'list' and _r['kind'] == 'series name':
        _m = re.search(r'\]\(([\d.]+)\)', _r['text'])
        if _m: MOVED[_r['version']] = _m.group(1)
LETTER = re.compile(r'letter from the game director|friday with means|monthly development update', re.I)    # dev_letters.py SERIES
# the version live on a day: the last one with a page of its own dated on or before it
_dated = []
for _f in os.listdir(os.path.join(harvest, 'notes', 'versions')):
    if _f.endswith('.json') and _f[:-5] in version_pages:
        _d = json.load(open(os.path.join(harvest, 'notes', 'versions', _f), encoding='utf-8')).get('date', '')
        if re.fullmatch(r'\d{4}-\d\d-\d\d', _d or ''): _dated.append((_d, [int(n) for n in _f[:-5].split('.')], _f[:-5]))
_dated.sort()
def live_at(d):
    d = (d or '').lstrip('~')[:10]
    best = None
    for dd, _, v in _dated:
        if dd <= d: best = v
        else: break
    return best
_want = {r['id'] for r in csv.DictReader(open(os.path.join(harvest, 'taste_sort.tsv'), encoding='utf-8'), delimiter='\t')
         if r['bin'] in ('keep', 'funcom') and r['source'] == 'legacy'}
_want |= {r['thread'] for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'event_threads.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)
          if r['saved copy'] and r['started'].lstrip('~') < '2004'}
# the developers' letters of 2002-03 that were forum threads (dev_letters_extra.tsv, kind archive-thread): hosted here
# too, so a letter on a version page opens the Timeline forum's copy, which leads back to the timeline, rather than the
# forum archive's (owner, 8 Dec 2026). dev_letters.py links them; they are filed on the letters board, and stay off the
# versions' forum lists, also when one is an event's thread too (they are under "From the developers")
_dlx = os.path.join(harvest, 'inventory', 'dev_letters_extra.tsv')
OLD_LETTERS = [r for r in csv.DictReader(open(_dlx, encoding='utf-8'), delimiter='\t') if r['kind'] == 'archive-thread'] \
    if os.path.exists(_dlx) else []
LETTER_KEYS |= {'O' + r['ref'] for r in OLD_LETTERS}
_want |= {r['ref'] for r in OLD_LETTERS}
load_archive(_want)
HOSTED_OLD = set(ARCHIVE)
def host_old(k, vs):
    """Writes a 2001-03 thread's pages, SITE/t/O<key>.html; returns its link and post count."""
    t = archive_thread(k, HOSTED_OLD)
    key = 'O' + k
    n = max(1, (len(t['posts']) + PER_PAGE - 1) // PER_PAGE)
    if not os.path.exists(os.path.join(out_t, key + '.html')):
        for i in range(1, n + 1):
            open(os.path.join(out_t, key + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                capsule(t, vs, key, i, n, len(t['posts'])))
    return key, len(t['posts'])
for r in csv.DictReader(open(os.path.join(harvest, 'taste_sort.tsv'), encoding='utf-8'), delimiter='\t'):
    if r['bin'] not in ('keep', 'funcom'): continue
    vs = list(dict.fromkeys(norm(x)[0] for x in r['versions'].split()))
    # a thread the sort kept but placed nowhere on the timeline (no version, or only numbers with no page that build_site.py
    # doesn't move to one) goes on the version live the day it was started (owner, 2 Dec 2026: "go by date")
    # (not a developers' letter: dev_letters.py puts those on the version page by date, under "From the developers")
    if not any(v in version_pages or MOVED.get(v) in version_pages for v in vs) and not LETTER.search(r['title'].replace('-', ' ')):
        lv = live_at(r['started'])
        if lv: vs = [lv]; counts['placed by date'] += 1
    if r['source'] == 'legacy' and r['id'] in HOSTED_OLD:
        key, posts = host_old(r['id'], [v for v in vs if v in version_pages])
        u = f'../t/{key}.html'
        counts['2001-03, copied from the forum archive'] += 1
    elif r['source'] == 'legacy':
        u, posts = f'https://anarchaeology.github.io/forums/thread/{r["id"]}.html', int(r['posts'] or 0)
        counts['linked to the forum archive'] += 1
    else:
        t = later_thread(r['id']) if r['source'] == 'later' else funcom_thread(r['id'], slugs.get(r['id']))
        if not t['posts']: counts['no saved posts'] += 1; continue
        t['title'] = t['title'] or r['title']
        key = ('F' if r['source'] == 'later' else 'N') + r['id']
        n = max(1, (len(t['posts']) + PER_PAGE - 1) // PER_PAGE)
        total = int(r['posts'] or 0)
        if total > len(t['posts']): counts['saved in part'] += 1
        for i in range(1, n + 1):
            open(os.path.join(out_t, key + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                capsule(t, [v for v in vs if v in version_pages], key, i, n, total))
        # a list counts the posts saved, the ones a reader can open (owner, 8 Dec 2026: the number we have); the page
        # itself still says how many the forum had ("Only the first 20 of its 586 posts were saved.")
        u, posts = f'../t/{key}.html', len(t['posts'])
        counts['hosted as capsules'] += 1
    # the sort's titles were read the lossy way (23 have U+FFFD); the page's own title, read right, replaces those
    # (a copied thread's is the archive's: the sort's lost some quote marks and two other characters)
    title = (ARCHIVE[r['id']]['title'].strip() if r['source'] == 'legacy' and r['id'] in ARCHIVE else
             t['title'] if r['source'] != 'legacy' and chr(0xfffd) in r['title'] else r['title'])
    for v in vs: links[v].append([title, u, posts, r['started']])
# Every saved thread about the 18.7 rebalance (HARVEST/inventory/rebalance_candidates.tsv) is on 18.7's own list,
# whichever the event shows (owner, 1 Dec 2026: the event's list is the curated view; 18.7's page has them all)
_rc = os.path.join(harvest, 'inventory', 'rebalance_candidates.tsv')
for r in csv.DictReader(open(_rc, encoding='utf-8'), delimiter='\t') if os.path.exists(_rc) else []:
    key = 'F' + r['thread']
    if any(x[1] == f'../t/{key}.html' for x in links['18.7']): continue
    t = later_thread(r['thread'])
    if not t['posts']: continue
    total = int(r['posts_listed'] or 0)
    if not os.path.exists(os.path.join(out_t, key + '.html')):
        n = max(1, (len(t['posts']) + PER_PAGE - 1) // PER_PAGE)
        for i in range(1, n + 1):
            open(os.path.join(out_t, key + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                capsule(t, ['18.7'] if '18.7' in version_pages else [], key, i, n, total))
        counts['hosted as capsules'] += 1
    links['18.7'].append([t['title'] or r['title_if_unsaved'], f'../t/{key}.html', len(t['posts']), t['posts'][0]['d'][:10]])
    counts['rebalance threads on 18.7'] += 1
for v in links: links[v].sort(key=lambda x: -x[2])
os.makedirs(os.path.join(site, 'data'), exist_ok=True)
json.dump(links, open(os.path.join(site, 'data', 'forum_links.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(dict(counts), '- versions with threads:', len(links))

# ---------- a single text of Funcom's as a page of its own (developer letters, news stories) ----------
def standalone_page(title, meta, who, role, date, body, key='A'):
    """A single text of Funcom's (a letter, a news story) as a thread of one post, on the articles board."""
    post = S.post(1, who, role, nice(date), body, '', '', '../')
    card = (f'By {who}, {nice(date[:10])}.' if who else f'{nice(date[:10])}.') + ' A Funcom article linked from the Timeline.'
    return S.page(title, '../', crumbs('articles', title), desc=card, body=
                  f'<div data-pagefind-body>{filters("articles", date)}<h2 hidden data-pagefind-meta="title">{esc(title)}</h2>{post}</div>'
                  + f'<p class="smallfont tf-source">{meta}</p>',
                  head_extra=info(key, 'articles', title, who, date, 1, [], 1), thread=True)
def site_relative(body, ts, host):
    """Pictures and links relative to Funcom's old site, pointed at the Wayback copy of the day the page was saved."""
    base = f'https://web.archive.org/web/{ts}'
    body = re.sub(r'src="(/[^"]*)"', lambda m: f'src="{base}im_/http://{host}{m.group(1)}"', body)
    body = re.sub(r'href="(/[^"]*)"', lambda m: f'href="{base}/http://{host}{m.group(1)}"', body)
    body = re.sub(r'href="(frontend\.cgi\?[^"]*)"', lambda m: f'href="{base}/http://{host}/wsp/anarchy/{m.group(1)}"', body)   # relative to /wsp/anarchy/
    # and the same site written out in full (its pictures, mostly): the site is gone, its Wayback copy isn't
    body = re.sub(r'src="(https?://(?:www\.)?anarchy-?online\.com/[^"]*)"', lambda m: f'src="{base}im_/{m.group(1)}"', body)
    return re.sub(r'href="(https?://(?:www\.)?anarchy-?online\.com/(?!forums)[^"]*)"', lambda m: f'href="{base}/{m.group(1)}"', body)
# Funcom news stories an event links (owner, 1 Dec 2026): the 2004 site's article between its CONTENT markers
NEWS = [('7346L', os.path.join(harvest, 'events', 'wayback', 'art_7346L.html'),
         'https://web.archive.org/web/20041224034924/http://www.anarchy-online.com/content/news/articles/7346L/')]
for nid, path, wb in NEWS:
    if not os.path.exists(path): continue
    s_ = read_page(path)
    c = s_[s_.find('<!-- CONTENT BEGIN -->'):s_.find('<!-- CONTENT END -->')]
    title = plain(re.search(r'<h2>(.*?)</h2>', c, re.S).group(1))
    d = re.search(r'<p><i>\s*(\d{1,2} \w+, \d{4})', c)
    date = datetime.strptime(d.group(1), '%d %B, %Y').strftime('%Y-%m-%d') if d else ''
    body = re.sub(r'(?s)^.*?</i></p>', '', c.split('</h2>', 1)[1], count=1).strip()
    body = clean(site_relative(body, re.search(r'/web/(\d+)/', wb).group(1), 'www.anarchy-online.com'))
    open(os.path.join(out_t, f'A{nid}.html'), 'w', encoding='utf-8', newline='\n').write(
        standalone_page(title, f"Funcom's website · {esc(nice(date))} · <a href=\"{esc(wb)}\">the original</a>", 'Funcom', '', date, body, f'A{nid}'))

# ---------- the threads about an event (HARVEST/inventory/event_threads.tsv), the same way ----------
# SITE/data/event_links.json: {event: [[title, url, posts, label], ...]}; label is the profession for the rebalance's
# threads (one per profession), else ''. A thread known only from a board listing (no saved copy) is left out.
from aoprof import PROF
ev, ev_counts = collections.defaultdict(list), collections.Counter()
# an event's threads are listed on the version page the event is on too (owner, 5 Dec 2026: the over-equipping threads
# belong on 14.2.1), and their pages name that version
EV_PAGE = {r['marker']: r['page'].strip() for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'events.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
def _thread_id(u): m = re.findall(r'(?:\bt/[A-Z]+|/forums/thread/)(l?\d+)', u); return m[0] if m else u    # (l: the beta forum's)
for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'event_threads.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if not r['saved copy']: ev_counts['no saved copy'] += 1; continue
    pg = EV_PAGE.get(r['event'], '')
    vs = [pg] if pg in version_pages else []
    tid, label = r['thread'], (r['note'].split(';')[0].strip() if r['note'].split(';')[0].strip() in PROF else '')
    if r['started'].lstrip('~') < '2004' and tid in HOSTED_OLD:
        key, posts = host_old(tid, vs)
        u = f't/{key}.html'
    elif r['started'].lstrip('~') < '2004':
        u, posts = f'https://anarchaeology.github.io/forums/thread/{tid}.html', int(r['posts'] or 0)
    else:
        funcom = 'forums.funcom.com' in r['saved copy']          # a forums.funcom.com topic (2018 on): its saved JSON
        key = ('N' if funcom else 'F') + tid
        t = funcom_thread(tid, None) if funcom else later_thread(tid)
        if not t['posts']: ev_counts['no saved posts'] += 1; continue
        t['title'] = t['title'] or r['title']
        n = max(1, (len(t['posts']) + PER_PAGE - 1) // PER_PAGE)
        total = int(r['posts'] or 0)                # the forum's own count: often only page 1 was saved
        if not os.path.exists(os.path.join(out_t, key + '.html')):
            for i in range(1, n + 1):
                open(os.path.join(out_t, key + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                    capsule(t, vs, key, i, n, total))
        u, posts = f't/{key}.html', len(t['posts'])          # the posts saved, as the version lists
    ev[r['event']].append([r['title'], u, posts, label])
    if (vs and _thread_id(u) not in {_thread_id(x[1]) for x in links.get(pg, [])}
            and not (u.startswith('t/O') and _thread_id(u) and 'O' + _thread_id(u) in LETTER_KEYS)):   # a letter: listed by dev_letters.py
        links.setdefault(pg, []).append([r['title'], ('../' + u) if u.startswith('t/') else u, posts, r['started'].lstrip('~')[:10]])
        ev_counts['also on its version page'] += 1
    ev_counts['linked'] += 1
# the 2002-03 letters not already written as an event's thread, on the version live the day each was posted (a page
# written above names its event's version; forum_lists.py adds the letter's own to its bar, from the version page that
# lists it under "From the developers")
letter_counts = collections.Counter()
for r in OLD_LETTERS:
    if r['ref'] not in HOSTED_OLD: letter_counts['not in the archive data'] += 1; continue
    if os.path.exists(os.path.join(out_t, f'O{r["ref"]}.html')): letter_counts['already hosted (an event thread)'] += 1; continue
    lv = live_at(r['date'])
    host_old(r['ref'], [lv] if lv in version_pages else [])
    letter_counts['hosted'] += 1
for k in ev: ev[k].sort(key=lambda x: (x[3] != '', x[3], -x[2]))     # a general thread first, then by profession
json.dump(ev, open(os.path.join(site, 'data', 'event_links.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(POST_PAGES, open(os.path.join(site, 'data', 'post_pages.json'), 'w', encoding='utf-8'), ensure_ascii=False)
for v in links: links[v].sort(key=lambda x: -x[2])
json.dump(links, open(os.path.join(site, 'data', 'forum_links.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('event threads:', dict(ev_counts), '- events with threads:', len(ev))
print('2002-03 letters:', dict(letter_counts))

# ---------- links between threads (owner, 1 Dec 2026: as the forum archive does) ----------
# A link in a post to a forum thread or post goes to our own copy where we have one: a hosted post (every post keeps its
# forum id as an anchor, p<id>), a hosted thread, or a 2001-03 thread in the forum archive; anything else goes to the
# Wayback Machine (the forum's own addresses no longer answer). The forum's relative "view post" links in quotes
# (showthread.php?p=N) pointed at nothing here before this.
THREAD_LINK = re.compile(r'(?:showthread|printthread|showpost)\.php\?(?:(?:[^#]*?[&;])?(?:threadid|t)=(\d+)|(\d+)(?=-|&|$|#)|(?:[^#]*?[&;])?p(?:ostid)?=(\d+))', re.I)
FORUM_HOST = re.compile(r'^(?:https?://(?:www\.)?(?:forums(?:-archive)?\.anarchy-?online\.com|anarchy-?online\.com/forums?)(?::\d+)?)?/?(?=(?:showthread|printthread|showpost)\.php)', re.I)
archive_threads = {f[:-5] for f in os.listdir(os.path.join(harvest, '..', '..', 'anarchaeology-forums', 'thread'))} \
    if os.path.isdir(os.path.join(harvest, '..', '..', 'anarchaeology-forums', 'thread')) else set()
def post_map(folder):
    pm, tm = {}, {}
    for f in os.listdir(folder):
        # (not the 2001 beta forum's threads, Ol: their thread and post numbers are their own, and the links fixed here are
        # to forums.anarchy-online.com; code review of #43)
        if not f.endswith('.html') or f.startswith('Ol'): continue
        k = f[:-5].split('-')[0]
        if f[:-5] == k: tm[k[1:]] = f                       # page 1 of thread <id>
        for pid in re.findall(r'<article class="[^"]*post[^"]*" id="p(\d+)"', open(os.path.join(folder, f), encoding='utf-8').read()):
            pm[pid] = f
    return pm, tm
def relink(folder, up=''):
    pm, tm = post_map(os.path.join(site, 't'))
    n = collections.Counter()
    def fix(m):
        raw = html.unescape(m.group(1))
        u = re.sub(r'^https?://web\.archive\.org/web/\d+[a-z_]*/', '', raw)
        if not FORUM_HOST.match(u): return m.group(0)
        t = THREAD_LINK.search(u)
        if not t: return m.group(0)
        tid, pid = t.group(1) or t.group(2), t.group(3) or (re.search(r'#post(\d+)', u) or [None, None])[1]
        if pid and pid in pm: n['to a post we host'] += 1; new = f'{up}{pm[pid]}#p{pid}'
        elif tid and tid in tm: n['to a thread we host'] += 1; new = up + tm[tid]
        elif tid and tid in archive_threads: n['to the forum archive'] += 1; new = f'https://anarchaeology.github.io/forums/thread/{tid}.html'
        else:
            n['to the Wayback Machine'] += 1
            new = raw if raw.startswith('https://web.archive.org/') else \
                'https://web.archive.org/web/2015/http://forums.anarchy-online.com/' + FORUM_HOST.sub('', u)
        return f'href="{html.escape(new)}"'
    for f in os.listdir(folder):
        if not f.endswith('.html') or f == 'index.html': continue
        p = os.path.join(folder, f)
        s = open(p, encoding='utf-8').read()
        head, sep, body = s.partition('<div data-pagefind-body>')       # the posts only: not the thread's own link to its original
        if not sep: continue
        posts, src, rest = body.partition('<p class="smallfont tf-source">')       # (nor the line under them)
        new = head + sep + re.sub(r'href="([^"]+)"', fix, posts) + src + rest
        if new != s: open(p, 'w', encoding='utf-8', newline='\n').write(new)
    return n
print('links between threads:', dict(relink(out_t)))
