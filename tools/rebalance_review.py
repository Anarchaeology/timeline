# A local review page for the 18.7 rebalance's threads (owner, 1 Dec 2026: compare the candidates, then choose).
# Official = started by the profession's Professional (Funcom's designated player liaison) or by Funcom; player = any
# other thread, a semi-official pick when it is about the changes, well discussed, and no better thread exists.
#   python -I rebalance_review.py HARVEST SITE OUT
# Reads HARVEST/inventory/rebalance_candidates.tsv and event_threads.tsv; hosts every saved candidate as a capsule in
# OUT (review/rb, git-ignored: never inside SITE, which is published) and writes OUT/index.html, linking the built site
# for its stylesheet and hosted threads. Runs thread_links.py first, for
# its readers and its capsule page (which rebuilds SITE/t and data/*.json exactly as it always does).
import sys, os, re, csv, html, runpy
harvest, site, out = sys.argv[1:4]
UP = os.path.relpath(site, out).replace(os.sep, '/') + '/'     # from OUT to the built site
here = os.path.dirname(os.path.abspath(__file__))
sys.argv = [os.path.join(here, 'thread_links.py'), harvest, site]
T = runpy.run_path(sys.argv[0], run_name='thread_links')
esc, later_thread, capsule, pages, PER_PAGE = html.escape, T['later_thread'], T['capsule'], T['pages'], T['PER_PAGE']
reb = os.path.join(harvest, 'events', 'rebalance')
for f in os.listdir(reb):                       # pages the rebalance research fetched later (wb_t<id>.html)
    m = re.fullmatch(r'wb_t(\d+)\.html', f)
    if m and m.group(1) not in pages: pages[m.group(1)].append((1, os.path.join(reb, f), ''))

listed = {r['thread'] for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'event_threads.tsv'), encoding='utf-8'), delimiter='\t')}
os.makedirs(out, exist_ok=True)
def at_site(h): return h.replace('href="../', f'href="{UP}').replace('src="../', f'src="{UP}')   # a capsule's links, made for SITE/t
rows, prof = [], None
cands = list(csv.DictReader(open(os.path.join(harvest, 'inventory', 'rebalance_candidates.tsv'), encoding='utf-8'), delimiter='\t'))
cands.sort(key=lambda r: (r['profession'] != 'General', r['profession']))     # each profession once: General, then A-Z
for r in cands:
    t = later_thread(r['thread'])
    if t['posts']:
        n = max(1, (len(t['posts']) + PER_PAGE - 1) // PER_PAGE)
        for i in range(1, n + 1):
            open(os.path.join(out, f'F{r["thread"]}' + ('' if i == 1 else f'-{i}') + '.html'), 'w', encoding='utf-8', newline='\n').write(
                at_site(capsule(t, [], 'F' + r['thread'], i, n, int(r['posts_listed'] or 0))))
        title = f'<a href="F{r["thread"]}.html">{esc(t["title"] or r["title_if_unsaved"])}</a>'
        started, saved = esc(T['nice'](t['posts'][0]['d'])[:-7]), f'{len(t["posts"])} saved'
    else:
        continue        # never archived anywhere (Wayback checked 1 Dec 2026): left off the page, kept in the TSV
    if r['profession'] != prof:
        prof = r['profession']; rows.append(f'<tr><th colspan="6">{esc(prof)}</th></tr>')
    rows.append(f'<tr class="{r["kind"]}"><td>{r["kind"]}</td><td>{title}<br><span class="why">{esc(r["note"] or "")}</span></td>'
                f'<td>{esc(r["starter"])}</td><td>{started}</td><td>{r["posts_listed"] if r["posts_listed"] != "0" else ""}</td>'
                f'<td>{saved}{" · <b>in the list</b>" if r["thread"] in listed else ""}</td></tr>')
page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Rebalance threads - review</title><link rel="stylesheet" href="{UP}site.css"><style>'
        'table{border-collapse:collapse;width:100%;font-size:.9rem}td,th{padding:.35rem .5rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}'
        'th{padding-top:1.2rem;font-family:var(--display);font-size:1.05rem}tr.official td:first-child{color:var(--notum)}tr.player td:first-child{color:var(--muted)}'
        '</style></head><body><main class="wrap" style="padding-block:1.5rem 3rem"><h1>18.7 rebalance threads: candidates</h1>'
        '<p class="why">Local review page. Official: started by the Professional or by Funcom. Player: a semi-official pick if it is about the '
        'changes, well discussed, and nothing better exists. Posts: the count in the board listing where known; saved: posts we hold.</p>'
        '<table><tr><td>kind</td><td>thread</td><td>started by</td><td>started</td><td>posts</td><td>saved</td></tr>' + ''.join(rows) + '</table></main></body></html>')
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write(page)
T['relink'](out, UP + 't/')               # links between threads, to the hosted copies in SITE/t
print('review page:', os.path.join(out, 'index.html'), '-', sum(1 for x in rows if 'saved' in x and 'not saved' not in x), 'hosted')
