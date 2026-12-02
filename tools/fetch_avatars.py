# The forum avatars the hosted 2004-2015 threads show (owner, 2 Dec 2026: "download them"), from the Wayback Machine's
# copies of Funcom's forum archive (forums-archive.anarchy-online.com/images/avatars/<file>).
#   python -I fetch_avatars.py HARVEST
# Reads the saved thread pages in HARVEST/forum and forum_retry for the avatar files they show, asks the Wayback
# Machine's capture listing which it saved, and fetches each once, one request at a time, a few seconds apart, into
# HARVEST/avatars/<file>. HARVEST/avatars/done.tsv: file, capture, status. Run again, it skips what it has.
import sys, os, re, json, glob, time, urllib.request
harvest = sys.argv[1]
out = os.path.join(harvest, 'avatars')
os.makedirs(out, exist_ok=True)
UA = {'User-Agent': 'anarchaeology-archive/1.0 (forum history research)'}
def get(url, tries=2):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r: return r.read()
        except Exception as e:
            err = e
            time.sleep(20)
    raise err
need = set()
for f in glob.glob(os.path.join(harvest, 'forum', 'files', '*')) + glob.glob(os.path.join(harvest, 'forum_retry', 'files', '*')):
    s = open(f, encoding='latin-1').read()
    need.update(x.lower() for x in re.findall(r'<img src="/images/avatars/([^"]+)"', s))
cdx = json.loads(get('https://web.archive.org/cdx/search/cdx?url=forums-archive.anarchy-online.com/images/avatars/*'
                     '&output=json&fl=timestamp,original&collapse=urlkey&filter=statuscode:200'))[1:]
saved = {}
for ts, orig in cdx:
    saved.setdefault(orig.split('/images/avatars/')[1].lower(), (ts, orig))
done_path = os.path.join(out, 'done.tsv')
done = {l.split('\t')[0] for l in open(done_path, encoding='utf-8')} if os.path.exists(done_path) else set()
todo = sorted(x for x in need if x in saved and x not in done)
print(len(need), 'avatar files shown;', len(saved), 'saved on the Wayback Machine;', len(todo), 'to fetch', flush=True)
fails = 0
with open(done_path, 'a', encoding='utf-8', newline='\n') as log:
    for i, fn in enumerate(todo, 1):
        ts, orig = saved[fn]
        try:
            b = get(f'https://web.archive.org/web/{ts}id_/{orig}')
            open(os.path.join(out, fn), 'wb').write(b)
            log.write(f'{fn}\t{ts}\tok\n'); fails = 0
        except Exception as e:
            log.write(f'{fn}\t{ts}\terror {type(e).__name__}\n'); fails += 1
            if fails >= 5: print('stopping: five errors in a row', flush=True); break
        log.flush()
        if i % 25 == 0: print(i, 'of', len(todo), flush=True)
        time.sleep(3)
print('done', flush=True)
