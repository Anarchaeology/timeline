# Looks for patch notes our sources lack, in pages the Wayback Machine saved around the time they came out.
#   python -I find_lost_notes.py OUT funcom2002   Funcom's live/test notes pages saved 28 Jun - 1 Aug 2002 (14.4.1)
#   python -I find_lost_notes.py OUT sites2001    2001 fan and news sites' pages saved 25 Jun - 15 Sep 2001 (11.4, 11.5)
#   python -I find_lost_notes.py OUT search       searches what HarvestWayback.cs downloaded for the missing versions
# The first two write OUT/<mode>/plan.tsv for HarvestWayback.cs (download into OUT/<mode>/); listings are kept in
# OUT/<mode>/listings/ so a rerun asks nothing twice. One request at a time, 7 s apart, three tries 60 s apart.
# Fan sites come from Funcom's AO Sites page as saved on 1 Aug 2001, plus the big news sites of the time.
import sys, os, re, time, html, urllib.request, urllib.parse

out, mode = sys.argv[1], sys.argv[2]
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
folder = os.path.join(out, mode)
os.makedirs(os.path.join(folder, 'listings'), exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            data = urllib.request.urlopen(req, timeout=300).read().decode('utf-8', 'replace')
            time.sleep(7)
            return data
        except Exception as e:
            print('failed:', url[:120], e); time.sleep(60)
    return None

def cdx(name, params):
    path = os.path.join(folder, 'listings', re.sub(r'[^\w.-]+', '_', name) + '.txt')
    if os.path.exists(path): return open(path, encoding='utf-8').read()
    text = get('http://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(params, doseq=True))
    if text is None or text.lstrip().startswith('<'):        # failed, or an error page ("Temporarily Offline")
        print(f'listing failed for {name}; nothing kept, a rerun asks again')
        return ''
    open(path, 'w', encoding='utf-8', newline='\n').write(text)
    return text

def write_plan(rows):
    with open(os.path.join(folder, 'plan.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for ts, url, note in rows: f.write(f'{ts}\t{url}\t{note}\n')
    print(len(rows), 'pages planned in', os.path.join(folder, 'plan.tsv'))

if mode == 'funcom2002':
    have = set()
    harvest = os.path.join(out, '..')
    for l in open(os.path.join(harvest, 'done.tsv'), encoding='utf-8'):
        r = l.split('\t')
        if len(r) > 3: have.add(r[3])
    rows = []
    for prefix in ('anarchy-online.com/content/game/inproduction/', 'anarchy-online.com/community/messages/',
                   'anarchy-online.com/content/downloads/patches', 'anarchy-online.com/community/patch'):
        text = cdx(prefix, {'url': prefix, 'matchType': 'prefix', 'from': '20020628', 'to': '20020801',
                            'filter': ['statuscode:200', 'mimetype:text/html'], 'fl': 'timestamp,original',
                            'collapse': 'digest'})
        for line in text.splitlines():
            ts, url = line.split(' ', 1)
            if ts not in have: rows.append((ts, url, f'funcom {ts[:8]}'))
    write_plan(sorted(set(rows)))

elif mode == 'sites2001':
    keep = os.path.join(folder, 'listings', 'aosites.html')
    if not os.path.exists(keep):
        page = get('http://web.archive.org/web/20010801150506id_/http://216.74.158.92/community/aosites.html')
        if not page or page.lstrip().startswith('<html><head><meta charset="UTF-8"><title>Internet Archive'):
            sys.exit('could not fetch the AO Sites page; rerun later')
        open(keep, 'w', encoding='utf-8', newline='\n').write(page)
    page = open(keep, encoding='utf-8').read()
    SHOPS = re.compile(r'digitalriver|amazon|ebay|microsoft|apple\.com|adobe|macromedia|netscape|doubleclick|'
                       r'gamestop|ebgames|bestbuy|shop|store', re.I)
    hosts = []
    for href in re.findall(r'href="(https?://[^"]+)"', page, re.I):
        u = urllib.parse.urlsplit(html.unescape(href))
        if (u.hostname and '216.74.158.92' not in u.hostname and 'funcom' not in u.hostname
                and not SHOPS.search(u.hostname + u.path)):
            base = u.hostname.lower() + (u.path.rsplit('/', 1)[0] if u.path.count('/') > 1 else '')
            if base not in hosts: hosts.append(base)
    hosts += [h for h in ('ao.stratics.com', 'aovault.ign.com', 'ao.warcry.com', 'www.mmorpg.com/anarchy')
              if h not in hosts]
    print(len(hosts), 'sites')
    NEWSY = re.compile(r'news|patch|update|notes|archive|index|default|main|home|beta|changes', re.I)
    rows = []
    for h in hosts:
        text = cdx(h, {'url': h + '/', 'matchType': 'prefix', 'from': '20010625', 'to': '20010915',
                       'filter': ['statuscode:200', 'mimetype:text/html'], 'fl': 'timestamp,original',
                       'collapse': 'urlkey', 'limit': '3000'})
        pages = [l.split(' ', 1) for l in text.splitlines() if ' ' in l]
        def score(p):
            path = urllib.parse.urlsplit(p[1]).path
            return (0 if re.search(r'patch|notes|changes', path, re.I) else 1 if NEWSY.search(path) or path in ('', '/') else 2,
                    len(path))
        keep = [p for p in sorted(pages, key=score) if score(p)[0] < 2][:12]   # the most news-like pages only
        rows += [(ts, url, f'site {h}') for ts, url in keep]
        print(f'{h}: {len(pages)} pages saved, {len(keep)} kept')
    write_plan(rows)

elif mode == 'search':
    WANT = re.compile(r'(?<![\d.])(11\.[3-6]|12\.0|14\.4\.1)(?![\d%])')
    for sub in ('funcom2002', 'sites2001'):
        done = os.path.join(out, sub, 'done.tsv')
        if not os.path.exists(done): continue
        for l in open(done, encoding='utf-8'):
            r = l.rstrip('\n').split('\t')
            if len(r) < 9 or r[2] != 'ok' or 'html' not in r[4]: continue
            path = os.path.join(out, sub, 'files', r[8])
            if not os.path.exists(path):      # removed since: Windows Defender quarantined two aofixers.8m.com pages
                print(f'skipped (file gone, probably quarantined): {r[8]}'); continue
            s = open(path, encoding='latin-1').read()
            text = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style)\b.*?</\1>', '', s)))
            for m in WANT.finditer(text):
                ctx = re.sub(r'\s+', ' ', text[max(0, m.start() - 120):m.end() + 160])
                if re.search(r'patch|version|notes|update|build|client|changes', ctx, re.I):
                    print(f'{r[3]} {m.group(1)} {r[1][:90]}\n    {ctx}')
