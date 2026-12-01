# Finds the later eras' design files that make_later_plan.py's asset list misses, for HarvestWayback.cs.
#   python -I make_later_extras.py LATERFOLDER pages    adds to LATERFOLDER/assets_once_plan.tsv
#   python -I make_later_extras.py LATERFOLDER css      adds to LATERFOLDER/css_plan.tsv (output in LATERFOLDER/css/)
# "pages": the grey site's stylesheet and scripts end in .tpl (frontend_css.tpl, config_js.tpl), its Flash headers
# are named only inside scripts (new SWFObject("/anarchy/frontend/img/hdr/hdrFront.swf", ...)), the land-control
# maps come from lcmaps.anarchy-online.com, and the icon is a .ico; make_later_plan.py looks for none of these.
# "css": the stylesheets, once downloaded, name the pictures they draw (url(...)): panel frames, backgrounds, bullets.
# Either way one copy per file, the earliest saved: the Wayback Machine answers with the copy nearest the date asked
# for, so a file not saved in 2007 comes from the next year it was. Files already saved or planned are left out.
import sys, os, re, html, urllib.parse

out, mode = sys.argv[1], sys.argv[2]
HOSTS = ('www.anarchy-online.com', 'anarchy-online.com', 'launcher.anarchy-online.com', 'lcmaps.anarchy-online.com')
EXT = re.compile(r'\.(gif|jpe?g|png|css|js|swf|tpl|ico)$', re.I)

def norm(u):
    u = urllib.parse.urlsplit(u.strip())
    host = 'www.anarchy-online.com' if u.hostname == 'anarchy-online.com' else u.hostname
    return host + u.path.lower() + ('?' + u.query if u.query else '')

def rows(path):
    return [l.rstrip('\n').split('\t') for l in open(path, encoding='utf-8')] if os.path.exists(path) else []

known = set()
for sub in ('assets', 'assets_once', 'css'):
    known |= {norm(r[1]) for r in rows(os.path.join(out, sub, 'done.tsv')) if len(r) > 2}
for p in ('assets_once_plan.tsv', 'css_plan.tsv'):
    known |= {norm(r[1]) for r in rows(os.path.join(out, p)) if len(r) > 1}

def refs(s, page, rx):
    base = re.search(r'<base\s+href="([^"]+)"', s, re.I)
    for m in rx.finditer(s):
        ref = html.unescape(next(g for g in m.groups() if g)).strip()
        url = urllib.parse.urljoin(base.group(1) if base else page, ref).split('#')[0]
        u = urllib.parse.urlsplit(url)
        if u.hostname in HOSTS and EXT.search(u.path): yield url

new = {}
def add(ts, url):
    k = norm(url)
    if k in known: return
    if k not in new or ts < new[k][0]:
        u = urllib.parse.urlsplit(url)
        new[k] = (ts, f'http://{u.hostname}{u.path}' + ('?' + u.query if u.query else ''))

if mode == 'pages':
    # Any quoted or attribute address with a design file's ending, wherever it stands (scripts included); a quoted
    # string has to hold a path, since alt="AS_Epi_101.jpg" names a picture without saying where it is
    rx = re.compile(r'''(?:src|background|href|data|value)\s*=\s*["']?([^"'\s>]+)|url\(\s*["']?([^"')]+)|["']([^"'\s<>]*/[^"'\s<>]+\.(?:swf|tpl|ico|css|js|gif|jpe?g|png))["']''', re.I)
    for r in rows(os.path.join(out, 'pages', 'done.tsv')):
        if len(r) < 9 or r[2] != 'ok' or r[4] != 'text/html': continue
        s = open(os.path.join(out, 'pages', 'files', r[8]), encoding='latin-1').read()
        for url in refs(s, r[1], rx): add(r[3], url)
    target, note = os.path.join(out, 'assets_once_plan.tsv'), 'design extra'
    mode_write = 'a'
else:
    rx = re.compile(r'''url\(\s*["']?([^"')]+)|@import\s+["']([^"']+)''', re.I)
    for sub in ('assets', 'assets_once'):
        for r in rows(os.path.join(out, sub, 'done.tsv')):
            if len(r) < 9 or r[2] != 'ok' or not re.search(r'css', r[4] + r[1], re.I): continue
            s = open(os.path.join(out, sub, 'files', r[8]), encoding='latin-1').read()
            for url in refs(s, r[1], rx): add(r[3], url)
    target, note, mode_write = os.path.join(out, 'css_plan.tsv'), 'from stylesheet', 'a'   # added to, so it can be rerun

with open(target, mode_write, encoding='utf-8', newline='\n') as f:
    for ts, url in sorted(new.values()): f.write(f'{ts}\t{url}\t{note}\n')
print(len(new), 'more files planned in', os.path.basename(target))
for ts, url in sorted(new.values(), key=lambda x: x[1])[:40]: print(' ', ts[:4], url)
