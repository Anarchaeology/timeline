# Asks Funcom's patch server (update.anarchy-online.com/patches/, the files the launcher's "exepatches" page links)
# for the date of each patch file the FTP lists, without downloading anything: one HEAD request each, 3 s apart.
#   python -I patch_server_dates.py HARVEST
# Reads HARVEST/ftp/cd_patches.txt for the file names and writes HARVEST/ftp/update_server.tsv (name, HTTP status,
# Last-Modified, length), keeping what an earlier run already asked, so it can be rerun. Its dates sometimes keep a
# file's original upload where the FTP copy was put up again later (17.1.1-to-17.1.2: FTP October 2008, this server
# 14 February 2007, the day Funcom posted 17.1.2's notes).
import sys, os, re, time, urllib.request
from email.utils import parsedate_to_datetime

harvest = sys.argv[1]
UA = 'AnarchaeologyPatchNotes/1.0 (personal research on Anarchy Online history; one request at a time)'
names = []
for l in open(os.path.join(harvest, 'ftp', 'cd_patches.txt'), encoding='utf-8', errors='replace'):
    m = re.search(r'\s((?:AOPatch_v|AnarchyOnlinePatch)\S+\.exe)\s*$', l)
    if m and m.group(1) not in names: names.append(m.group(1))
out = os.path.join(harvest, 'ftp', 'update_server.tsv')
done = {}
if os.path.exists(out):
    for l in open(out, encoding='utf-8'):
        r = l.rstrip('\n').split('\t')
        if len(r) >= 4 and r[0] != 'name' and r[1] not in ('', 'error'): done[r[0]] = r
print(len(names), 'patch files;', len(done), 'already asked')
for i, n in enumerate(names):
    if n in done: continue
    row = [n, 'error', '', '']
    for attempt in range(3):
        try:
            req = urllib.request.Request('http://update.anarchy-online.com/patches/' + n, method='HEAD', headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as resp:
                lm = resp.headers.get('Last-Modified', '')
                row = [n, str(resp.status), parsedate_to_datetime(lm).strftime('%Y-%m-%d %H:%M:%S') if lm else '',
                       resp.headers.get('Content-Length', '')]
            break
        except urllib.error.HTTPError as e:
            row = [n, str(e.code), '', '']; break
        except Exception as e:
            print('failed:', n, e); time.sleep(30)
    done[n] = row
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('name\tstatus\tlast modified (GMT)\tlength\n')
        for r in done.values(): f.write('\t'.join(r) + '\n')
    if i % 50 == 0: print(f'{i + 1}/{len(names)}', n, row[1], row[2])
    time.sleep(3)
ok = sum(1 for r in done.values() if r[1] == '200')
print(f'{len(done)} asked: {ok} found on the patch server')
