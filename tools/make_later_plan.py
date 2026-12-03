# Plans the download of the patch notes' later homes, for the text, the dates and the look of patches after
# early 2007. Two steps, each followed by a HarvestWayback.cs run:
#
#   python -I make_later_plan.py pages OUTFOLDER
#     A few CDX listings (7 s apart), then OUTFOLDER/pages_plan.tsv:
#       - the grey site (2007-2015, www.anarchy-online.com/wsp/anarchy/frontend.cgi): every news article
#         (func=publish.show ... func_id=N) once, its earliest saved copy; Funcom's release notes were articles. Lists
#         and front pages (func=frontend.show) once per half-year, for the design and for the article titles.
#       - the modern site's front page (2015-2020), once per half-year, for the design.
#       - the launcher's pages (launcher.anarchy-online.com, 2007-2025): every distinct saved copy of its patch
#         pages (when a copy was saved helps date the notes), other pages once per half-year.
#   python -I make_later_plan.py assets OUTFOLDER
#     Reads the pages fetched into OUTFOLDER/pages/ and writes OUTFOLDER/assets_plan.tsv: the images, stylesheets
#     and scripts they use on Funcom's hosts, once per year.
import sys, os, re, time, html, urllib.request, urllib.parse
from collections import defaultdict

mode, out = sys.argv[1:3]
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
HOSTS = ('www.anarchy-online.com', 'anarchy-online.com', 'launcher.anarchy-online.com')

def cdx(url, match, frm, to, collapse='digest'):
    q = urllib.parse.urlencode({'url': url, 'matchType': match, 'from': frm, 'to': to,
                                'filter': ['statuscode:200', 'mimetype:text/html'], 'collapse': collapse,
                                'fl': 'timestamp,original', 'limit': '20000'}, doseq=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request('http://web.archive.org/cdx/search/cdx?' + q, headers={'User-Agent': UA})
            text = urllib.request.urlopen(req, timeout=600).read().decode('utf-8', 'replace')
            time.sleep(7)
            return sorted(l.split(' ', 1) for l in text.splitlines() if l.strip())
        except Exception as e:
            print(url, 'listing failed:', e); time.sleep(60)
    sys.exit(f'could not list {url}')

def half(ts): return ts[:4] + ('a' if ts[4:6] <= '06' else 'b')

if mode == 'pages':
    os.makedirs(out, exist_ok=True)
    plan = {}
    def add(key, ts, url, note):
        if key not in plan: plan[key] = (ts, url, note)        # rows come sorted, so the first is the earliest

    grey = cdx('www.anarchy-online.com/wsp/anarchy/frontend.cgi', 'prefix', '2007', '2016')
    for ts, url in grey:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(html.unescape(url)).query)
        func, fid, tpl = q.get('func', [''])[0], q.get('func_id', [''])[0], q.get('template', [''])[0]
        if func == 'publish.show' and fid: add(('article', fid), ts, url, f'grey article {fid}')
        elif func == 'frontend.show': add(('grey list', tpl, fid, half(ts)), ts, url, f'grey {tpl or "page"} {fid} {half(ts)}')
    print('grey site:', len(grey), 'saved copies,', sum(k[0] == 'article' for k in plan), 'articles')

    for ts, url in cdx('anarchy-online.com/', 'exact', '2015', '2020'):
        add(('modern', half(ts)), ts, url, f'modern front page {half(ts)}')

    launcher = cdx('launcher.anarchy-online.com/', 'prefix', '2007', '2025')
    for ts, url in launcher:
        path = urllib.parse.urlsplit(url).path.lower()
        if 'patch' in path: add(('launcher', url, ts), ts, url, 'launcher patches')   # every distinct copy
        else: add(('launcher page', path, half(ts)), ts, url, f'launcher {path} {half(ts)}')
    print('launcher:', len(launcher), 'distinct saved copies')

    with open(os.path.join(out, 'pages_plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for ts, url, note in sorted(plan.values()): f.write(f'{ts}\t{url}\t{note}\n')
    kinds = defaultdict(int)
    for k in plan: kinds[k[0]] += 1
    print(len(plan), 'pages to fetch:', dict(kinds))

elif mode == 'assets':
    done = [l.rstrip('\n').split('\t') for l in open(os.path.join(out, 'pages', 'done.tsv'), encoding='utf-8')]
    ref_rx = re.compile(r'''(?:src|background|href|data|value)\s*=\s*["']?([^"'\s>]+)|url\(\s*["']?([^"')]+)''', re.I)
    wanted = re.compile(r'\.(gif|jpe?g|png|css|js|swf)$', re.I)
    plan = {}
    for r in done:
        if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
        saved, page = r[3], r[1]
        s = open(os.path.join(out, 'pages', 'files', r[8]), encoding='latin-1').read()
        base = re.search(r'<base\s+href="([^"]+)"', s, re.I)
        for m in ref_rx.finditer(s):
            ref = html.unescape(m.group(1) or m.group(2)).strip()
            if ref.startswith(('javascript:', 'mailto:', '#', 'data:')): continue
            url = urllib.parse.urljoin(base.group(1) if base else page, ref).split('#')[0]
            u = urllib.parse.urlsplit(url)
            if u.hostname not in HOSTS or not wanted.search(u.path): continue
            host = 'launcher.anarchy-online.com' if u.hostname.startswith('launcher') else 'www.anarchy-online.com'
            key = (host + u.path.lower() + ('?' + u.query if u.query else ''), saved[:4])
            if key not in plan or saved < plan[key][0]:
                plan[key] = (saved, f'http://{host}{u.path}' + ('?' + u.query if u.query else ''))
    with open(os.path.join(out, 'assets_plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for (path, year), (ts, url) in sorted(plan.items()):
            f.write(f'{ts}\t{url}\tdesign {year}\n')
    print(len(plan), 'design files to fetch,', len({k[0] for k in plan}), 'distinct names')
