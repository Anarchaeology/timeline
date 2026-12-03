# Lists everything the Wayback Machine saved of the grey site's articles (2007-2016,
# www.anarchy-online.com/wsp/anarchy/frontend.cgi?func=publish.show ... func_id=N), in full. make_later_plan.py's
# single listing stopped at 20,000 saved copies, which left most articles saved after 2008 out.
#   python -I make_grey_listing.py LATERFOLDER
# Asks how many pages the listing has, then fetches them one at a time (7 s apart; three tries, 60 s apart) into
# LATERFOLDER/grey_listing/page_N.txt, skipping pages already there, so it can be rerun. Then writes
# LATERFOLDER/grey_articles.tsv: one line per article (func_id, earliest saved copy, its address, how many copies,
# and its title where a downloaded page names it), and prints counts by year and by kind of title.
import sys, os, re, time, html, urllib.request, urllib.parse, collections

out = sys.argv[1]
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
folder = os.path.join(out, 'grey_listing'); os.makedirs(folder, exist_ok=True)
base = {'url': 'www.anarchy-online.com/wsp/anarchy/frontend.cgi?func=publish.show', 'matchType': 'prefix',
        'from': '2006', 'to': '2017', 'filter': ['statuscode:200', 'mimetype:text/html'], 'fl': 'timestamp,original'}

def ask(extra):
    # The page count is asked for with the address alone: with the filters and field list it comes back as "- -".
    q = urllib.parse.urlencode({**({k: base[k] for k in ('url', 'matchType')} if 'showNumPages' in extra else base), **extra}, doseq=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request('http://web.archive.org/cdx/search/cdx?' + q, headers={'User-Agent': UA})
            text = urllib.request.urlopen(req, timeout=600).read().decode('utf-8', 'replace')
            time.sleep(7)
            return text
        except Exception as e:
            print('listing failed:', extra, e); time.sleep(60)
    sys.exit(f'could not list {extra}')

n_path = os.path.join(folder, 'pages.txt')
if not os.path.exists(n_path) or not open(n_path).read().strip().isdigit(): open(n_path, 'w').write(ask({'showNumPages': 'true'}).strip())
pages = int(open(n_path).read().strip())
print(pages, 'listing pages')
for p in range(pages):
    path = os.path.join(folder, f'page_{p}.txt')
    if os.path.exists(path) and os.path.getsize(path) > 0: continue
    text = ask({'page': str(p)})                 # asked before the file is opened, so a failed page leaves no empty file
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    print('page', p + 1, 'of', pages)

arts = {}
for p in range(pages):
    for line in open(os.path.join(folder, f'page_{p}.txt'), encoding='utf-8'):
        f = line.split(' ', 1)
        if len(f) < 2: continue
        ts, url = f[0], f[1].strip()
        m = re.search(r'func_id=(\d+)', html.unescape(url))
        if not m or 'publish.show' not in url: continue
        a = arts.setdefault(m.group(1), [ts, url, 0])
        a[2] += 1
        if ts < a[0]: a[0], a[1] = ts, url

# Titles from every downloaded page that links to an article
titles = {}
link = re.compile(r'<a[^>]+href="([^"]*func_id=(\d+)[^"]*)"[^>]*>(.*?)</a>', re.S | re.I)
for sub in ('pages', 'articles'):
    done = os.path.join(out, sub, 'done.tsv')
    if not os.path.exists(done): continue
    for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
        if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
        s = open(os.path.join(out, sub, 'files', r[8]), encoding='latin-1').read()
        for href, fid, text in link.findall(s):
            t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', text))).strip()
            if 'publish.show' in html.unescape(href) and t: titles.setdefault(fid, t)

def kind(t):
    if not t: return 'no title known'
    if re.search(r'release notes|patch notes|hotfix|hot-fix|update notes|preliminary|test ?server|testlive', t, re.I): return 'release notes'
    if re.search(r'community update', t, re.I): return 'community update'
    return 'other news'

with open(os.path.join(out, 'grey_articles.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('func_id\tfirst saved\taddress\tcopies\ttitle\n')
    for fid in sorted(arts, key=int):
        ts, url, n = arts[fid]
        f.write(f'{fid}\t{ts}\t{url}\t{n}\t{titles.get(fid, "")}\n')
fetched = set()
for sub in ('pages', 'articles'):
    done = os.path.join(out, sub, 'done.tsv')
    if os.path.exists(done):
        for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
            if len(r) > 2 and r[2] == 'ok' and (m := re.search(r'publish\.show.*?func_id=(\d+)', html.unescape(r[1]))): fetched.add(m.group(1))
print(len(arts), 'articles saved;', len(fetched & set(arts)), 'already downloaded')
by_year = collections.Counter(a[0][:4] for a in arts.values())
print('by year first saved:', ', '.join(f'{y}: {n}' for y, n in sorted(by_year.items())))
kinds = collections.Counter(kind(titles.get(fid, '')) for fid in arts)
print('by title:', dict(kinds))
for k in ('release notes', 'community update'):
    missing = [fid for fid in arts if kind(titles.get(fid, '')) == k and fid not in fetched]
    print(f'  {k}: {kinds[k]}, not downloaded yet {len(missing)}')
