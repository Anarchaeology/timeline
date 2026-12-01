# Finds the grey site's release-note articles that make_later_plan.py's listing missed (its listing of
# www.anarchy-online.com/wsp/anarchy/frontend.cgi stopped at 20,000 saved copies) and plans their download.
#   python -I make_grey_articles_plan.py LATERFOLDER [--list]      (--list: only print what it would look up)
# Reads the pages already fetched into LATERFOLDER/pages/ for links to articles (func=publish.show ... func_id=N)
# whose titles look like patch notes, asks the Wayback Machine for the earliest saved copy of each one not fetched
# yet (one CDX request per article, 7 s apart), and writes LATERFOLDER/articles_plan.tsv for HarvestWayback.cs
# (output in LATERFOLDER/articles/). Prints the titles it chose and the ones it couldn't find saved.
import sys, os, re, time, html, urllib.request, urllib.parse

out = sys.argv[1]
list_only = '--list' in sys.argv
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
PATCHY = re.compile(r'release notes|patch|hotfix|hot-fix|update notes|test server|testlive|preliminary|'
                    r'\bversion \d|\b1[4-9]\.\d', re.I)
NOT_PATCH = re.compile(r'^community update\b', re.I)

def rows(folder):
    p = os.path.join(out, folder, 'done.tsv')
    return [l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8')] if os.path.exists(p) else []

have = set()
for folder in ('pages', 'articles'):
    for r in rows(folder):
        if len(r) > 2 and r[2] == 'ok' and (m := re.search(r'func=publish\.show.*?func_id=(\d+)', html.unescape(r[1]))):
            have.add(m.group(1))

link = re.compile(r'<a[^>]+href="([^"]*func_id=(\d+)[^"]*)"[^>]*>(.*?)</a>', re.S | re.I)
wanted = {}
for r in rows('pages'):
    if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
    s = open(os.path.join(out, 'pages', 'files', r[8]), encoding='latin-1').read()
    for href, fid, text in link.findall(s):
        title = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', text))).strip()
        if 'publish.show' in html.unescape(href) and PATCHY.search(title) and not NOT_PATCH.search(title):
            wanted.setdefault(fid, title)
missing = {fid: t for fid, t in wanted.items() if fid not in have}
print(len(wanted), 'patch-note articles named;', len(wanted) - len(missing), 'already fetched;', len(missing), 'to look up')
if list_only:
    for fid, t in sorted(missing.items(), key=lambda x: int(x[0])): print(' ', fid, t)
    sys.exit()

def earliest(fid):
    # Article addresses almost always start "...?func=publish.show&template=content&func_id=N", which keeps the
    # listing small; any other order of the parameters is looked for only when that finds nothing.
    base = 'www.anarchy-online.com/wsp/anarchy/frontend.cgi?func=publish.show'
    return lookup(f'{base}&template=content&func_id={fid}', fid) or lookup(base, fid)

def lookup(url, fid):
    q = urllib.parse.urlencode({'url': url, 'matchType': 'prefix',
                                'filter': ['statuscode:200', f'original:.*func_id={fid}(&.*)?$'], 'fl': 'timestamp,original',
                                'limit': '1'}, doseq=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request('http://web.archive.org/cdx/search/cdx?' + q, headers={'User-Agent': UA})
            text = urllib.request.urlopen(req, timeout=300).read().decode('utf-8', 'replace')
            time.sleep(7)
            return text.split() if text.strip() else None
        except Exception as e:
            print(fid, 'lookup failed:', e); time.sleep(60)
    return None

plan, unsaved = [], []
for fid, title in sorted(missing.items(), key=lambda x: int(x[0])):
    hit = earliest(fid)
    if hit: plan.append((hit[0], hit[1], f'grey article {fid}: {title}')); print('found', fid, title, hit[0])
    else: unsaved.append((fid, title))
with open(os.path.join(out, 'articles_plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    for r in plan: f.write('\t'.join(r) + '\n')
print(len(plan), 'to fetch;', len(unsaved), 'not saved:', '; '.join(f'{fid} {t}' for fid, t in unsaved))
