# Lists every distinct saved copy (by content digest) of Funcom's patch-note pages on anarchy-online.com, as a
# plan for HarvestWayback.cs. One CDX request per prefix, a few seconds apart.
#   python make_page_plan.py OUT.tsv
import sys, time, urllib.request, urllib.parse
TARGETS = [  # (address, match type)
    ("anarchy-online.com/content/game/inproduction/live/", "prefix"),
    ("anarchy-online.com/content/game/inproduction/test/", "prefix"),
    ("anarchy-online.com/content/game/inproduction/", "exact"),
    ("anarchy-online.com/content/game/inproduction/test", "exact"),
    ("anarchy-online.com/content/game/inproduction/live", "exact"),
    ("anarchy-online.com/community/messages/patch.html", "exact"),
    ("anarchy-online.com/community/patch.html", "exact"),
    ("anarchy-online.com/community/messages/exepatch.html", "exact"),
    ("anarchy-online.com/community/exepatch.html", "exact"),
    ("anarchy-online.com/content/downloads/patches/", "prefix"),
]
SKIP = ("/images/", ".jpg", ".gif", ".css", "target=", "dgdgdfg", "/man")
rows = []
for addr, mt in TARGETS:
    q = urllib.parse.urlencode({"url": addr, "matchType": mt, "to": "2010", "filter": ["statuscode:200", "mimetype:text/html"],
                                "collapse": "digest", "fl": "timestamp,original,digest"}, doseq=True)
    req = urllib.request.Request("http://web.archive.org/cdx/search/cdx?" + q, headers={"User-Agent": "AnarchaeologyPatchNotes/1.0"})
    for attempt in range(3):
        try:
            text = urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace"); break
        except Exception as e:
            print("retry", addr, e, file=sys.stderr); time.sleep(20)
    else:
        sys.exit("CDX failed for " + addr)
    n = 0
    for line in text.splitlines():
        p = line.split(" ")
        if len(p) != 3 or not p[0].isdigit() or any(s in p[1] for s in SKIP): continue
        rows.append((p[0], p[1], p[2])); n += 1
    print(addr, mt, n, file=sys.stderr)
    time.sleep(4)
seen, out = set(), []
for ts, url, dg in rows:
    if (url, dg) in seen: continue  # same content saved again later (collapse only drops neighbours)
    seen.add((url, dg)); out.append((ts, url, dg))
with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
    for ts, url, dg in out: f.write(f"{ts}\t{url}\tdigest {dg}\n")
print(len(out), "copies", file=sys.stderr)
