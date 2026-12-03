# Reads the dated news on an item-database site's front page (auno.org, antiguardians.org, aodb.info ...) as the
# Wayback Machine saved it, without fetching every saved copy.
#   python -I db_news.py OUT NAME URL [FROM [TO]]       e.g. db_news.py harvest/dbsites auno auno.org/ 2002 2012
# A front page shows its latest few news items, so neighbouring copies overlap. It takes the first saved copy of each
# month, and wherever a copy's oldest item is newer than the previous copy's newest (news may have been missed in
# between), fetches the copy halfway between, until the gap closes or no copies are left between. Writes
# OUT/NAME/news.tsv (date, the item's text, the first copy it was seen in) and OUT/NAME/gaps.tsv (stretches no saved
# copy covers). Copies are kept in OUT/NAME/pages/, the listing in OUT/NAME/listing.txt, so it can be rerun.
# One request at a time, 7 s apart; three tries, 60 s apart.
import sys, os, re, time, html, urllib.request, urllib.parse
from datetime import datetime

out, name, url = sys.argv[1:4]
start, end = (sys.argv[4] if len(sys.argv) > 4 else '2001'), (sys.argv[5] if len(sys.argv) > 5 else '2013')
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
folder = os.path.join(out, name)
os.makedirs(os.path.join(folder, 'pages'), exist_ok=True)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
fetches = 0

def get(u):
    global fetches
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=300).read()
            time.sleep(7); fetches += 1
            return data
        except Exception as e:
            print('failed:', u[:110], e); time.sleep(60)
    return None

listing = os.path.join(folder, 'listing.txt')
if not os.path.exists(listing):
    q = urllib.parse.urlencode({'url': url, 'filter': 'statuscode:200', 'fl': 'timestamp,digest',
                                'collapse': 'digest', 'from': start, 'to': end})
    data = get('http://web.archive.org/cdx/search/cdx?' + q)
    if data is None or data.lstrip().startswith(b'<'): sys.exit('could not list the saved copies; rerun later')
    open(listing, 'wb').write(data)
copies = [l.split()[0] for l in open(listing, encoding='utf-8') if l.strip()]
print(len(copies), 'distinct saved copies of', url)

MONTHS = {m: i for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}
DATE = re.compile(r'(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+((?:19|20)\d\d)'
                  r'|(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*,?\s+((?:19|20)\d\d)'
                  r'|((?:19|20)\d\d)-(\d\d)-(\d\d)|(\d{1,2})[./](\d{1,2})[./]((?:19|20)\d\d))', re.I)

def items(ts):
    path = os.path.join(folder, 'pages', ts + '.html')
    if not os.path.exists(path):
        data = get(f'http://web.archive.org/web/{ts}id_/http://{url}')
        if data is None: return None
        open(path, 'wb').write(data)
    s = open(path, encoding='latin-1').read()
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', s)
    lines = [re.sub(r'\s+', ' ', l).strip() for l in html.unescape(re.sub(r'<[^>]+>', '\n',
             re.sub(r'(?i)<br\s*/?>', '\n', s))).split('\n')]
    lines = [l for l in lines if l]
    found = []
    for i, l in enumerate(lines):
        m = DATE.search(l)
        if not m or len(l) > 160: continue
        g = m.groups()
        try:
            if g[0]: d = datetime(int(g[2]), MONTHS[g[0][:3].lower()], int(g[1]))
            elif g[4]: d = datetime(int(g[5]), MONTHS[g[4][:3].lower()], int(g[3]))
            elif g[6]: d = datetime(int(g[6]), int(g[7]), int(g[8]))
            else: d = datetime(int(g[11]), int(g[10]), int(g[9]))
        except ValueError: continue
        if not (2000 <= d.year <= 2025): continue
        text = ' / '.join(lines[i:i + 3])[:300]
        found.append((d.strftime('%Y-%m-%d'), text))
    return found

seen = {}                        # (date, text) -> first copy it was seen in
got = {}                         # copy -> its items
def look(i):
    if i in got: return got[i]
    it = items(copies[i])
    got[i] = it or []
    for d, t in got[i]: seen.setdefault((d, t), copies[i])
    return got[i]

def span(i):
    ds = sorted(d for d, _ in look(i))
    return (ds[0], ds[-1]) if ds else None

def fill(i, j):
    """Fetch copies between i and j until each neighbour pair overlaps or none are left between them."""
    a, b = span(i), span(j)
    if j - i <= 1 or not a or not b or b[0] <= a[1]: return
    mid = (i + j) // 2
    look(mid)
    fill(i, mid); fill(mid, j)

seeds, month = [], None
for k, ts in enumerate(copies):
    if ts[:6] != month: seeds.append(k); month = ts[:6]
if seeds and seeds[-1] != len(copies) - 1: seeds.append(len(copies) - 1)
for a, b in zip(seeds, seeds[1:]):
    look(a); look(b); fill(a, b)

with open(os.path.join(folder, 'news.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('date\ttext\tfirst seen in copy\n')
    for (d, t), ts in sorted(seen.items()): f.write(f'{d}\t{t}\t{ts}\n')
fetched = sorted(got)
gaps = []
for i, j in zip(fetched, fetched[1:]):
    a, b = span(i), span(j)
    if a and b and b[0] > a[1]: gaps.append((a[1], b[0], copies[i], copies[j]))
with open(os.path.join(folder, 'gaps.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('news up to\tnext news from\tcopy before\tcopy after\n')
    for g in gaps: f.write('\t'.join(g) + '\n')
print(f'{len(got)} of {len(copies)} copies read ({fetches} requests this run); {len(seen)} dated items; '
      f'{len(gaps)} stretches no saved copy covers')
