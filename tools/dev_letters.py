# The developers' letters between patches, for the version pages' "From the developers" list (owner, 1 Dec 2026):
# Letter from the Game Director (Morrison, 2007-08), Friday with Means (2008-11), Monthly Development Update (2012-16).
#   python -I dev_letters.py HARVEST SITE
# Reads Funcom's own site articles (HARVEST/later/grey_articles.tsv, their saved copies in later/articles) and the forum
# threads of the same letters (HARVEST/forum, forum_retry; hosted as capsules in SITE/t when thread_links.py hosts them).
# Writes HARVEST/inventory/dev_letters.tsv: date, how the date is known, series, title, link, source. A letter on both the
# site and the forum is listed once, by its forum thread when we host it (players' replies included), else its site copy.
# Run after thread_links.py. Funcom's site pages are not rehosted: they link to their Wayback copy.
import sys, os, re, csv, html, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post_html import read_page as read, repair
from datetime import datetime
harvest, site = sys.argv[1:3]
sys.stdout.reconfigure(encoding='utf-8')

SERIES = [('Letter from the Game Director', r'letter from the game director'), ('Friday with Means', r'friday with means'),
          ('Monthly Development Update', r'monthly development update')]
def series(title):
    for name, rx in SERIES:
        if re.search(rx, title.replace('-', ' '), re.I): return name
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December'
ABBR = {m[:3]: m for m in MONTHS.split('|')}
def month_of(t):
    """The month a title names, 'YYYY-MM' (Monthly Development Update: March 2012), else None."""
    m = re.search(rf'({MONTHS})\.?,?\s+(?:of\s+)?(\d{{4}})', t) or re.search(rf'({MONTHS})\s+\d{{1,2}}\w*,?\s+(\d{{4}})', t)
    return f'{m.group(2)}-{MONTHS.split("|").index(m.group(1)) + 1:02d}' if m else None
KNOWN = {'2662': ('2011-12-16', "same day as Means' Passing the Torch"),
         '2305': ('2007-08-28', 'its forum thread 505667, 28 Aug 2007')}     # Morrison's August 2007 letter, first saved in November     # Lindelu's first letter
def title_date(t):
    t = re.sub(r'\b(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.', lambda m: ABBR[m.group(1)[:3]], t)
    m = re.search(rf'({MONTHS})\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})', t) or re.search(rf'(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({MONTHS}),?\s+(\d{{4}})', t)
    if m:
        a, b, y = m.groups()
        mon, day = (a, b) if a[0].isalpha() else (b, a)
        return datetime.strptime(f'{mon} {day} {y}', '%B %d %Y').strftime('%Y-%m-%d'), 'title'
    return None, None
def plain(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()

letters = []
# --- Funcom's site articles ---
saved = {}
for r in (l.rstrip('\n').split('\t') for l in open(os.path.join(harvest, 'later', 'articles', 'done.tsv'), encoding='utf-8')):
    m = re.search(r'func_id=(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
    if m: saved.setdefault(m.group(1), os.path.join(harvest, 'later', 'articles', 'files', r[8]))
_lf = os.path.join(harvest, 'later', 'articles', 'letters')            # fetched for the letter pages, 1 Dec 2026
for f in os.listdir(_lf) if os.path.isdir(_lf) else []:
    if f.endswith('.html'): saved.setdefault(f.split('_')[0], os.path.join(_lf, f))
for r in csv.DictReader(open(os.path.join(harvest, 'later', 'grey_articles.tsv'), encoding='utf-8'), delimiter='\t'):
    r['title'] = repair(r['title'])
    s = series(r['title'])
    if not s: continue
    d, how = title_date(r['title'])
    if not d and r['func_id'] in saved:        # the article's own dateline: "December 16th, 2011 - Passing the Torch"
        t = plain(read(saved[r['func_id']]))
        m = re.search(rf'({MONTHS}) (\d{{1,2}})(?:st|nd|rd|th)?, (\d{{4}}) - ', t)
        if m: d, how = datetime.strptime(' '.join(m.groups()), '%B %d %Y').strftime('%Y-%m-%d'), 'article dateline'
    if not d and r['func_id'] in KNOWN: d, how = KNOWN[r['func_id']]
    if not d:
        d, how = f'{r["first saved"][:4]}-{r["first saved"][4:6]}-{r["first saved"][6:8]}', 'first saved (on or before)'
        mo = month_of(r['title'])          # "- March 2008": no later than the month it names
        if mo and mo < d[:7]:
            y, mm = map(int, mo.split('-'))
            d, how = (datetime(y + mm // 12, mm % 12 + 1, 1) - __import__('datetime').timedelta(days=1)).strftime('%Y-%m-%d'), 'month in title (by its end)'
    letters.append(dict(date=d, how=how, series=s, title=r['title'].strip(), link=f'https://web.archive.org/web/{r["first saved"]}/{r["address"]}',
                        source=f'site article {r["func_id"]}'))
# --- the forum threads of the same letters ---
POSTDATE = re.compile(r'class="date"[^>]*>(.*?)</span>', re.S)
threads = {}
for sub in ('forum', 'forum_retry'):
    for r in (l.rstrip('\n').split('\t') for l in open(os.path.join(harvest, sub, 'done.tsv'), encoding='utf-8')):
        m = re.search(r'showthread\.php\?(\d+)-([^/&]+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if not m or re.search(r'/page\d+$', r[1]) or m.group(1) in threads: continue
        title = html.unescape(m.group(2)).replace('-', ' ')
        if not series(title): continue
        s = read(os.path.join(harvest, sub, 'files', r[8]))
        tt = re.search(r'<title>(.*?)</title>', s, re.S)
        if tt: title = re.sub(r'\s*-\s*Anarchy Online Bulletin Board\s*$', '', plain(tt.group(1)))
        pd = POSTDATE.search(s)
        d = None
        if pd:
            mm = re.match(r'(\w{3})\w* (\d+)\w*, (\d{4})', plain(pd.group(1)))
            if mm: d = datetime.strptime(' '.join(mm.groups()), '%b %d %Y').strftime('%Y-%m-%d')
        if not d: continue
        cap = os.path.join(site, 't', f'F{m.group(1)}.html')
        link = f't/F{m.group(1)}.html' if os.path.exists(cap) else f'https://web.archive.org/web/{r[3]}/{html.unescape(r[1])}'
        threads[m.group(1)] = dict(date=d, how='first post', series=series(title), title=title, link=link, source=f'forum thread {m.group(1)}')
# one entry per letter: the same series and date (within 4 days) is the same letter
def key(x): return x['series'], x['date']
out = []
for t in sorted(threads.values(), key=lambda x: x['date']):
    out.append(t)
for a in sorted(letters, key=lambda x: x['date']):
    da = datetime.strptime(a['date'], '%Y-%m-%d')
    twin = next((t for t in threads.values() if t['series'] == a['series'] and (abs((datetime.strptime(t['date'], '%Y-%m-%d') - da).days) <= 4
                 # a monthly update by its month; not a letter whose title names its day (October 1st, 2010 was dropped for the 22nd's)
                 or (not title_date(a['title'])[0] and month_of(a['title']) and month_of(a['title']) == month_of(t['title'])))), None)
    if twin and twin['link'].startswith('t/'): continue          # we host the forum thread: that one, with its replies
    if twin: out.remove(twin)                                    # neither hosted: Funcom's own site copy
    out.append(a)
out.sort(key=lambda x: x['date'])

# --- each site letter hosted as a page of its own, SITE/t/A<func_id>.html (owner, 1 Dec 2026: "capsule them") ---
# Funcom's words in the site's look, with "the original" linking its Wayback copy. The letter is the page's <div
# class="content"> after its <h1>: a teaser paragraph (dropped when the full text repeats it), then the letter. Pictures
# and links relative to Funcom's site go to the Wayback copy. Shares thread_links.py's cleaning (item links to auno.org)
# and its links between threads, so it runs thread_links.py first.
import runpy, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    T = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thread_links.py'), run_name='thread_links')
# the articles this writes (A and L pages) are written afresh: last build's go first, so one no longer made isn't left
# behind on the forum's lists (thread_links.py's own news stories, T['NEWS'], stay)
_keep = {'A' + nid + '.html' for nid, _, _ in T['NEWS']}
for _f in os.listdir(os.path.join(site, 't')):
    if _f[0] in 'AL' and _f not in _keep: os.remove(os.path.join(site, 't', _f))
esc = html.escape
def author(x, fid):
    if x['series'] == 'Friday with Means' or fid == '2661': return 'Means', 'Game Director'
    if x['series'] == 'Letter from the Game Director': return ('Silirrion', 'Game Director') if x['date'] < '2008-09-17' else ('Lindelu', 'Game Director')
    return 'Funcom', ''
def top_ps(c):
    """The top-level <p> blocks of Funcom's article body (they nest: <p><p>teaser</p></p>)."""
    out, depth, st = [], 0, None
    for m in re.finditer(r'(?i)<(/?)p\b[^>]*>', c):
        if not m.group(1):
            if depth == 0: st = m.end()
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0: out.append(c[st:m.start()])
    return out
def letter_body(s, ts):
    i, j = s.find('<div class="content">'), s.find('<!-- /centerLeft')
    if i < 0 or j < 0: return None
    ps = [x for x in top_ps(s[i + len('<div class="content">'):j]) if plain(x)]
    # the site's layout: the title (<h1>), a teaser, then the letter; the teaser goes ("Full text after the jump.")
    ps = [x for x in ps if not re.match(r'(?is)\s*<h1>', x)]
    c = ''.join(f'<p>{x}</p>' for x in (ps[1:] if len(ps) > 1 else ps))
    return T['clean'](T['site_relative'](c, ts, 'www.anarchy-online.com'))
def letter_page(x, body, who, key='A'):
    meta = f"Funcom's website · {esc(T['nice'](x['date']))} · <a href=\"{esc(x['wayback'])}\">the original</a>"
    return T['standalone_page'](x['title'], meta, who[0], who[1], x['date'], body, key)
hosted = 0
for x in out:
    if not x['source'].startswith('site article'): continue
    fid = x['source'].split()[-1]
    if fid not in saved: continue
    ts = re.search(r'/web/(\d+)/', x['link']).group(1)
    body = letter_body(read(saved[fid]), ts)
    if not body or len(plain(body)) < 40: continue
    x['wayback'] = x['link']
    open(os.path.join(site, 't', f'A{fid}.html'), 'w', encoding='utf-8', newline='\n').write(letter_page(x, body, author(x, fid), f'A{fid}'))
    x['link'] = f't/A{fid}.html'; hosted += 1
# --- the letters of 2001-2007 (owner, 1 Dec 2026): HARVEST/inventory/dev_letters_extra.tsv, gathered from the forum dump,
# Funcom's old news pages and the Wayback Machine. kind: archive-thread (a 2001-03 forum thread: thread_links.py hosts it
# from the forum archive's data, else it links the archive's page),
# news-2001 / news-2004 (Funcom's site before 2007: the text in <div id="content">), wsp-article (the 2007+ site, as
# above), old-forum-thread (a 2004-07 thread saved from the Wayback: hosted like the others).
def news_body(s, ts):
    # the 2001-02 layout: <h2>title</h2><p class="newsByline">by Gaute Godager - Game Director - Sun, 25 Nov 2001 ...</p>
    m = re.search(r'(?s)<h2[^>]*>.*?</h2>\s*<p class="newsByline">(.*?)</p>', s)
    if m:
        end = s.find('<!-- #EndEditable', m.end())
        c = s[m.end():end if end > 0 else None]
        by = [x.strip() for x in re.sub(r'^\s*by\s+', '', plain(m.group(1))).split(' - ')]
        c = re.sub(r'(?is)(</div>\s*)+$', '', c.strip())
        return T['clean'](T['site_relative'](c, ts, 'www.anarchy-online.com')), ', '.join(x for x in by[:2] if x and x != 'Anarchy Online' and not re.search(r'\d\d:\d\d:\d\d|^\w{3}, \d+ \w+, \d{4}$', x))      # "by Editor - Wed, 10 Oct 2001 23:00:00 Universal": no job named, the date is the post's
    if '<!-- CONTENT BEGIN -->' in s: c = s[s.find('<!-- CONTENT BEGIN -->'):s.find('<!-- CONTENT END -->')]
    else:
        i = s.find('<div id="content">'); j = s.find('<div id="barWrap">', i)
        if i < 0: return None, ''
        c = s[i + len('<div id="content">'):j if j > 0 else None]
    c = re.sub(r'(?is)^.*?<h2>.*?</h2>', '', c, count=1)                     # the title is the page's own heading
    m = re.match(r'(?is)\s*<p>\s*<i>(.*?)</i>\s*</p>', c)                    # "12 October, 2001<br />Dag Scheve, Web Editor"
    byline = ''
    if m:
        parts = [plain(x) for x in re.split(r'(?i)<br\s*/?>', m.group(1))]
        byline = parts[1] if len(parts) > 1 else ''
        c = c[m.end():]
    c = re.sub(r'(?is)</div>\s*$', '', c.strip())
    if not byline:      # the community pages sign off: "<em>Thomas <code>Cz</code> Johnsen</em> - Community Manager"
        # (one <em> only: a match ran from an earlier <em> in the text to the sign-off, June 2004's "corrected ) is ...")
        sig = re.findall(r'(?is)<em>((?:(?!<em\b|</em>).){1,80})</em>\s*-\s*([^<]{3,60}?)\s*</p>', c)
        if sig: byline = f'{plain(sig[-1][0])}, {plain(sig[-1][1])}'
    return T['clean'](T['site_relative'](c, ts, 'www.anarchy-online.com')), byline
def press_body(s, ts, title):
    # Funcom's press releases, 1999-2001: the text between its page template's markers, "back to news" left out
    m = re.search(r'(?s)<!-- #BeginEditable "(?:body|content)" -->(.*?)<!-- #EndEditable', s)
    if not m: return None
    c = re.sub(r'(?is)<p[^>]*>(?:\s|&nbsp;)*(?:<a [^>]*>\s*\[back to news\]\s*</a>)?(?:\s|&nbsp;)*</p>', '', m.group(1))
    m = re.match(r'(?is)\s*<p[^>]*>(.*?)</p>', c)                                 # 1999's opens with its title again
    if m and plain(m.group(1)).lower() == title.lower(): c = c[m.end():]
    c = re.sub(r'(?is)^\s*<h1\b.*?</h1>', '', c)                                 # the title is the page's own heading
    c = re.sub(r'(?is)<h2[^>]*>(?:\s|&nbsp;)*</h2>', '', c)
    c = re.sub(r'(?is)<h2[^>]*>(.*?)</h2>', r'<p>\1</p>', c)
    return T['clean'](T['site_relative'](c.strip(), ts, 'www.funcom.com'))
WHO = {'Game Director (Godager)': ('Gaute Godager', 'Game Director'), 'Community News': ('Funcom', 'Community News'),
       'Community Update': ('Funcom', 'Community Update')}
def who_of(r, byline):
    if byline:
        b = [x.strip() for x in byline.split(',')]
        return b[0], ', '.join(x for x in b[1:] if x and x != 'Anarchy Online')
    if 'Backen' in r['title']: return 'Andre Backen', 'President of Funcom'
    if 'Enge' in r['title'] or r['date'].startswith('2003-1'): return 'Marius Enge', 'Game Director'
    return WHO.get(r['series'], ('Funcom', ''))
_ex = os.path.join(harvest, 'inventory', 'dev_letters_extra.tsv')
repo = os.path.dirname(harvest)
extra_counts = collections.Counter()
for r in csv.DictReader(open(_ex, encoding='utf-8'), delimiter='\t') if os.path.exists(_ex) else []:
    x = dict(date=r['date'], how=r['how'], series=r['series'], title=r['title'].strip(), link=r['original'] or '', source=f'{r["kind"]} {r["ref"]}')
    local = os.path.join(repo, r['local']) if r.get('local') else ''
    ts = (re.search(r'/web/(\d+)', r['original'] or '') or [None, '2004'])[1]
    if r['kind'] == 'archive-thread':          # the Timeline forum's copy (thread_links.py hosts these), else the archive's
        x['link'] = (f't/O{r["ref"]}.html' if os.path.exists(os.path.join(site, 't', f'O{r["ref"]}.html'))
                     else f'https://anarchaeology.github.io/forums/thread/{r["ref"]}.html')
    elif local and os.path.exists(local):
        ref = re.sub(r'[^A-Za-z0-9_]+', '_', r['ref'])
        if r['kind'] in ('news-2001', 'news-2004', 'wsp-article', 'press'):
            if r['kind'] == 'wsp-article': body, byline = letter_body(read(local), ts), ''
            elif r['kind'] == 'press': body, byline = press_body(read(local), ts, r['title']), ''
            else: body, byline = news_body(read(local), ts)
            if body and len(plain(body)) >= 40:
                x['wayback'] = r['original']
                who = who_of(r, byline) if r['kind'] != 'wsp-article' else author(x, ref)
                open(os.path.join(site, 't', f'A{ref}.html'), 'w', encoding='utf-8', newline='\n').write(letter_page(x, body, who, f'A{ref}'))
                x['link'] = f't/A{ref}.html'
        elif r['kind'] == 'old-forum-thread':
            T['pages'][r['ref']] = [(1, local, r['original'])]
            t = T['later_thread'](r['ref'])
            if t['posts']:
                t['title'] = re.sub(r'^Anarchy Online Bulletin Board - ', '', t['title'] or x['title'])
                n = max(1, (len(t['posts']) + T['PER_PAGE'] - 1) // T['PER_PAGE'])
                for i in range(1, n + 1):
                    open(os.path.join(site, 't', f'L{r["ref"]}' + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                        T['capsule'](t, [], 'L' + r['ref'], i, n, 0))
                x['link'] = f't/L{r["ref"]}.html'  # L, not F: thread_links.py clears its own F pages on every run
    if not x['link']: extra_counts['no link, left out'] += 1; continue
    extra_counts['hosted' if x['link'].startswith('t/') else 'forum archive' if 'forums/thread' in x['link'] else 'wayback'] += 1
    out.append(x)
out.sort(key=lambda x: x['date'])
print('letters 2001-2007:', dict(extra_counts))
print('letters hosted as pages:', hosted, '- links between threads:', dict(T['relink'](os.path.join(site, 't'))))
with open(os.path.join(harvest, 'inventory', 'dev_letters.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('date\thow\tseries\ttitle\tlink\tsource\n')
    for x in out: f.write('\t'.join(x[k] for k in ('date', 'how', 'series', 'title', 'link', 'source')) + '\n')
c = collections.Counter((x['series'], 'hosted' if x['link'].startswith('t/') else 'wayback') for x in out)
print(len(out), 'letters:', dict(c))
print('dated by:', dict(collections.Counter(x['how'] for x in out)))
