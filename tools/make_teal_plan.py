# Plans the download of the teal forum's look (forums.anarchy-online.com, 2003-2006: vBulletin 2 and then 3 with
# Funcom's "anarchytheme3"), for styling the patch forum and the patch-notes front page. Two steps, each followed
# by a HarvestWayback.cs run:
#
#   python -I make_teal_plan.py pages OUTFOLDER
#     Lists saved board lists, thread lists, threads and profiles from 2003-2006 (a few CDX requests, 7 s apart)
#     and writes OUTFOLDER/pages_plan.tsv: about two of each kind per half-year, so both forum versions are covered.
#   python -I make_teal_plan.py assets OUTFOLDER
#     Reads the pages fetched into OUTFOLDER/pages/ and writes OUTFOLDER/assets_plan.tsv: every theme image,
#     stylesheet and script they use, once per year (Funcom may have changed a file under the same name).
#     Avatars, attachments and pictures in posts are left out.
import sys, os, re, time, html, urllib.request, urllib.parse
from collections import defaultdict

mode, out = sys.argv[1:3]
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
HOST = 'forums.anarchy-online.com'

def cdx(url, match='exact'):
    q = urllib.parse.urlencode({'url': url, 'matchType': match, 'from': '2003', 'to': '2006', 'filter': ['statuscode:200', 'mimetype:text/html'],
                                'collapse': 'timestamp:6', 'fl': 'timestamp,original', 'limit': '3000'}, doseq=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request('http://web.archive.org/cdx/search/cdx?' + q, headers={'User-Agent': UA})
            text = urllib.request.urlopen(req, timeout=300).read().decode('utf-8', 'replace')
            time.sleep(7)
            return [l.split(' ', 1) for l in text.splitlines() if l.strip()]
        except Exception as e:
            print(url, 'listing failed:', e); time.sleep(60)
    sys.exit(f'could not list {url}')

if mode == 'pages':
    os.makedirs(out, exist_ok=True)
    kinds = {'board list': cdx(HOST + '/index.php') + cdx(HOST + '/'),
             'thread list': cdx(HOST + '/forumdisplay.php', 'prefix'),
             'thread': cdx(HOST + '/showthread.php', 'prefix'),
             'profile': cdx(HOST + '/member.php', 'prefix')}
    plan = []
    for kind, rows in kinds.items():
        by_half = defaultdict(list)
        for ts, url in rows:
            by_half[ts[:4] + ('a' if ts[4:6] <= '06' else 'b')].append((ts, url))
        for half, rs in sorted(by_half.items()):
            rs.sort()
            for ts, url in {rs[0], rs[-1]}:                 # the first and last saved that half-year
                plan.append((ts, url, f'{kind} {half}'))
        print(kind, len(rows), 'saved months,', len(by_half), 'half-years')
    with open(os.path.join(out, 'pages_plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for r in sorted(plan): f.write('\t'.join(r) + '\n')
    print(len(plan), 'pages to fetch')

elif mode == 'assets':
    done = [l.rstrip('\n').split('\t') for l in open(os.path.join(out, 'pages', 'done.tsv'), encoding='utf-8')]
    ref_rx = re.compile(r'''(?:src|background|href)\s*=\s*["']?([^"'\s>]+)|url\(\s*["']?([^"')]+)''', re.I)
    wanted = re.compile(r'\.(gif|jpe?g|png|css|js)$', re.I)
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
            if u.hostname not in (HOST, 'www.' + HOST) or not wanted.search(u.path): continue
            if re.search(r'avatar|attachment|image\.php|/archive/', u.path, re.I): continue
            key = (u.path.lower() + ('?' + u.query if u.query else ''), saved[:4])
            if key not in plan or saved < plan[key][0]:
                plan[key] = (saved, f'http://{HOST}{u.path}' + ('?' + u.query if u.query else ''))
    with open(os.path.join(out, 'assets_plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for (path, year), (ts, url) in sorted(plan.items()):
            f.write(f'{ts}\t{url}\ttheme {year}\n')
    print(len(plan), 'theme files to fetch,', len({k[0] for k in plan}), 'distinct names')
