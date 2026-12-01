# Builds one page for marking presorted patch threads keep or drop by hand, whatever their source.
#   python -I review_page.py HARVEST OUT.html SOURCE=PRESORT.tsv [SOURCE=PRESORT.tsv ...]
# SOURCE is "legacy" (2001-2003, the published forum archive; PRESORT from presort_threads.py legacy) or "later"
# (2004 on, downloaded into HARVEST/forum; PRESORT from presort_threads.py later). Legacy threads link to their page
# on the published forum archive; downloaded ones open through view.html (they're saved as .php, which the preview
# server would offer as a download). Marks start from the suggestion and stay in the browser; "Export marks" gives a
# TSV (source, id, mark, title) to hand back.
import sys, os, re, json, shutil, time
STAMP = str(int(time.time()))      # a new viewer address each build, so a browser never keeps an old copy

harvest, out = sys.argv[1:3]
# --only SAMPLE.tsv: just the threads in a calibration sample (calibration_sample.py); --blank: every thread starts
# unmarked and the sort's suggestion is hidden, so it doesn't steer the owner's call
args = sys.argv[3:]
only = args[args.index('--only') + 1] if '--only' in args else None
blank = '--blank' in args
sources = [a.split('=', 1) for a in args if '=' in a]
KEYS = {'legacy': 'L', 'later': 'F', 'funcom': 'N'}
wanted = None
if only:
    wanted = {KEYS[l.split('	')[0]] + l.split('	')[1] for l in open(only, encoding='utf-8') if not l.startswith('#')}
first = {}
for sub in ('forum', 'forum_retry'):
    done = os.path.join(harvest, sub, 'done.tsv')
    if not os.path.exists(done): continue
    for r in (l.rstrip('\n').split('\t') for l in open(done, encoding='utf-8')):
        m = re.search(r'showthread\.php\?(\d+)', r[1]) if len(r) > 8 and r[2] == 'ok' else None
        if m and not re.search(r'/page\d+$', r[1]) and m.group(1) not in first:
            first[m.group(1)] = f'{sub}/files/{r[8]}'
items = []
for src, path in sources:
    for r in (l.rstrip('\n').split('\t') for l in open(path, encoding='utf-8') if not l.startswith('#')):
        # f: what the review window shows (it must allow framing); x: the thread's own address, opened in a new tab
        if src == 'legacy':
            link, key, label = f'https://anarchaeology.github.io/forums/thread/{r[0]}.html', 'L', '2001-03 archive'
            orig = link
        elif src == 'funcom':                 # forums.funcom.com refuses framing: the window shows our saved copy
            orig = f'https://forums.funcom.com/t/{r[8]}/{r[0]}' if len(r) > 8 and r[8] else f'https://forums.funcom.com/t/{r[0]}'
            saved = next((f'{d}/topics/{r[0]}.json' for d in ('funcomforum', 'announcements')
                          if os.path.exists(os.path.join(harvest, d, 'topics', r[0] + '.json'))), '')
            link = f'view.html?b={STAMP}#{saved}' if saved else orig
            key, label = 'N', '2018+ forums.funcom.com'
        else:
            link, key, label = (f'view.html?b={STAMP}#{first[r[0]]}' if r[0] in first else ''), 'F', '2004+ download'
            orig = link
        if wanted is not None and key + r[0] not in wanted: continue
        items.append(dict(k=key + r[0], src=label, s=r[1], why=r[3], b=r[4], d=r[5], p=r[6], t=r[7], f=link, x=orig))

viewer = '''<!doctype html><meta charset="utf-8"><title>Saved thread</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#e3e3e3}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--mute:#9a9a9a;--line:#2e2e2e}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:20px auto;max-width:860px;padding:0 16px}
h1{font-size:20px;margin:0 0 2px} .m{color:var(--mute);font-size:13px;margin-bottom:14px}
.post{border-top:1px solid var(--line);padding:10px 0} .who{font-weight:600;font-size:13px} .when{color:var(--mute);font-size:12px;margin-left:6px}
.text{margin-top:4px;overflow-wrap:anywhere} .text blockquote,.text .bbcode_quote{border-left:3px solid var(--line);margin:6px 0;padding-left:10px;color:var(--mute)}
.text img{max-width:100%}
</style>
<h1 id="t">Loading...</h1><div class="m" id="b"></div><div id="posts"></div>
<script>
// Shows a saved forum page (stored as .php, which the preview server would offer as a download): its title, board
// and the posts saved on it, without the forum's missing stylesheet and menus
const path = decodeURIComponent(location.hash.slice(1));
function post(who, when, htmlText) {
  const d = document.createElement("div"); d.className = "post";
  d.innerHTML = `<span class="who"></span><span class="when"></span><div class="text"></div>`;
  d.querySelector(".who").textContent = who; d.querySelector(".when").textContent = when;
  d.querySelector(".text").innerHTML = htmlText;
  document.getElementById("posts").appendChild(d);
}
if (path.endsWith(".json")) {          // a forums.funcom.com topic as its JSON (the live site refuses to be framed)
  fetch("../" + path).then(r => r.json()).then(t => {
    document.title = t.title; document.getElementById("t").textContent = t.title;
    document.getElementById("b").textContent = "forums.funcom.com · saved copy of the topic (first posts)";
    for (const p of (t.post_stream || {}).posts || [])
      post(p.username || "?", (p.created_at || "").slice(0, 16).replace("T", " "), p.cooked || "");
    if (!document.getElementById("posts").children.length) document.getElementById("posts").textContent = "No posts saved.";
  }).catch(e => document.getElementById("t").textContent = "Could not open " + path + ": " + e);
} else
fetch("../" + path).then(r => r.text()).then(t => {
  const doc = new DOMParser().parseFromString(t, "text/html");
  const title = (doc.querySelector("title") || {}).textContent || path;
  document.title = title; document.getElementById("t").textContent = title.trim();
  const crumbs = [...doc.querySelectorAll(".navbit a")].map(a => a.textContent.trim()).filter(Boolean);
  document.getElementById("b").textContent = crumbs.slice(1).join(" › ") + " · saved copy (page 1)";
  const out = document.getElementById("posts");
  const posts = doc.querySelectorAll("li.postbit, li.postbitlegacy, li[id^=post_]");
  for (const p of posts) {
    const who = (p.querySelector(".username, .popupmenu a") || {}).textContent || "?";
    const when = (p.querySelector(".date") || {}).textContent || "";
    const body = p.querySelector("blockquote.postcontent, .postcontent");
    if (!body) continue;
    body.querySelectorAll("script").forEach(s => s.remove());
    const d = document.createElement("div"); d.className = "post";
    d.innerHTML = `<span class="who"></span><span class="when"></span><div class="text"></div>`;
    d.querySelector(".who").textContent = who.trim(); d.querySelector(".when").textContent = when.replace(/\\s+/g, " ").trim();
    d.querySelector(".text").innerHTML = body.innerHTML;
    out.appendChild(d);
  }
  if (!out.children.length) out.textContent = "No posts found on this saved page.";
}).catch(e => document.getElementById("t").textContent = "Could not open " + path + ": " + e);
</script>'''

page = '''<!doctype html><meta charset="utf-8"><title>Patch thread review</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#e3e3e3;--keep:#1d7a3a;--drop:#b3261e;--unsure:#b07a00;--chip:#f2f2ef}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--mute:#9a9a9a;--line:#2e2e2e;--keep:#5cc77f;--drop:#f08070;--unsure:#e0b040;--chip:#242424}}
body{background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif;margin:20px auto;max-width:1100px;padding:0 16px}
h1{font-size:21px;margin:0 0 4px} p{color:var(--mute);margin:4px 0 12px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0;position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line);z-index:1}
input,select,button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--chip);color:var(--fg)}
.row{display:grid;grid-template-columns:92px 1fr 300px;gap:10px;padding:7px 0;border-bottom:1px solid var(--line);align-items:start}
.note{width:100%;box-sizing:border-box;min-height:34px;resize:vertical;font:13px/1.35 system-ui,sans-serif;padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:var(--chip);color:var(--fg)}
@media (max-width:760px){.row{grid-template-columns:92px 1fr}.note{grid-column:1 / -1}}
.marks button{width:42px;padding:3px 0;font-size:12px}
.marks button.on.keep{background:var(--keep);color:#fff;border-color:var(--keep)} .marks button.on.drop{background:var(--drop);color:#fff;border-color:var(--drop)}
.t a{color:var(--fg);text-decoration:none;font-weight:600} .t a:hover{text-decoration:underline}
.m{color:var(--mute);font-size:12px} .sug{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.03em}
.sug.keep{color:var(--keep)} .sug.drop{color:var(--drop)} .sug.unsure{color:var(--unsure)}
.changed{box-shadow:inset 3px 0 0 var(--unsure);padding-left:6px}
#count{color:var(--mute);font-size:13px}
#modal{position:fixed;inset:0;background:rgba(0,0,0,.45);display:none;z-index:10}
#modal.open{display:flex;align-items:center;justify-content:center}
#box{background:var(--bg);width:min(1100px,94vw);height:90vh;border-radius:10px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 10px 40px rgba(0,0,0,.35)}
#mhead{display:grid;grid-template-columns:1fr auto;gap:8px 12px;padding:10px 14px;border-bottom:1px solid var(--line)}
#mtitle{font-weight:700;font-size:15px} #mmeta{color:var(--mute);font-size:12px}
#mctl{display:flex;gap:6px;align-items:center;flex-wrap:wrap;justify-content:flex-end}
#mctl button.on.keep{background:var(--keep);color:#fff;border-color:var(--keep)} #mctl button.on.drop{background:var(--drop);color:#fff;border-color:var(--drop)}
#mctl a{font-size:13px;color:var(--fg)}
#mnote{grid-column:1 / -1}
#mframe{flex:1;border:0;width:100%;background:#fff}
#mhint{color:var(--mute);font-size:11px}
</style>
''' + '''<div class="m" style="float:right">built ''' + time.strftime('%d %b %Y %H:%M') + '''</div>
''' + ('''<h1>Patch thread review: calibration</h1>
<p>A sample of ''' + str(len(items)) + ''' threads from every era. Mark each Keep or Drop by your own judgement (the sort's suggestions are
hidden); the sort will learn your taste from these before cutting the rest. Marks stay in this browser; Export marks when done.
Titles open the thread.</p>''' if blank else '''<h1>Patch thread review</h1>
<p>Every candidate patch thread, 2001 to today, oldest first. Each starts with the sort's suggestion; click Keep or Drop to mark it
(unsure threads start unmarked; clicking a lit button again goes back to the suggestion). Marks stay in this browser. The rule:
keep what someone researching Anarchy Online's patch history would want. Titles open the thread.</p>''') + '''
<div class="bar">
<input id="q" placeholder="Search titles" size="22">
<select id="fs"><option value="">All suggestions</option><option>unsure</option><option>drop</option><option>keep</option></select>
<select id="fm"><option value="">Any mark</option><option value="keep">Marked keep</option><option value="drop">Marked drop</option><option value="none">Unmarked</option><option value="changed">Changed from suggestion</option></select>
<select id="fb"><option value="">All boards</option></select>
<select id="fy"><option value="">All years</option></select>
<button id="exp">Export marks</button>
<span id="count"></span>
</div>
<div id="list"></div>
<div id="modal"><div id="box">
  <div id="mhead">
    <div><div id="mtitle"></div><div id="mmeta"></div></div>
    <div id="mctl">
      <button id="mkeep" class="keep">Keep</button><button id="mdrop" class="drop">Drop</button>
      <button id="mprev" title="Previous (left arrow)">&larr; Prev</button><button id="mnext" title="Next (right arrow)">Next &rarr;</button>
      <a id="morig" target="_blank" rel="noopener">Open original &#8599;</a>
      <button id="mclose" title="Close (Esc)">&times;</button>
    </div>
    <textarea id="mnote" class="note" placeholder="Why (optional)" rows="1"></textarea>
    <div id="mhint">Keys when not typing: K keep, D drop, arrows previous/next, Esc close.</div>
  </div>
  <iframe id="mframe"></iframe>
</div></div>
<script>
const ITEMS = ''' + json.dumps(items, ensure_ascii=False) + ''';
const KEY = "review:" + ''' + json.dumps(os.path.splitext(os.path.basename(out))[0]) + ''';
const BLANK = ''' + ('true' if blank else 'false') + ''';
const BUILD = "''' + STAMP + '''";
let marks = {}, notes = {};
try { marks = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
try { notes = JSON.parse(localStorage.getItem(KEY + ":notes") || "{}"); } catch (e) {}
if (!BLANK) try {                         // marks made on the earlier page of 2004+ threads only
  const old = JSON.parse(localStorage.getItem("review:later_threads") || "{}");
  for (const [id, m] of Object.entries(old)) if (!("F" + id in marks)) marks["F" + id] = m;
} catch (e) {}
function save() { try { localStorage.setItem(KEY, JSON.stringify(marks)); localStorage.setItem(KEY + ":notes", JSON.stringify(notes)); } catch (e) {} }
const deflt = it => BLANK || it.s === "unsure" ? "" : it.s;
function mark(it) { return it.k in marks ? marks[it.k] : deflt(it); }
ITEMS.sort((a, b) => a.d.localeCompare(b.d) || a.t.localeCompare(b.t));
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
for (const [id, key] of [["fb", "b"], ["fy", "y"]]) {
  const vals = [...new Set(ITEMS.map(i => key === "y" ? i.d.slice(0, 4) : i.b))].filter(Boolean).sort();
  document.getElementById(id).insertAdjacentHTML("beforeend", vals.map(v => `<option>${esc(v)}</option>`).join(""));
}
const LIMIT = 1500;
let SHOWN = [];
function draw() {
  const q = document.getElementById("q").value.toLowerCase(), fs = document.getElementById("fs").value,
        fm = document.getElementById("fm").value, fb = document.getElementById("fb").value, fy = document.getElementById("fy").value;
  const shown = SHOWN = ITEMS.filter(i => (!q || i.t.toLowerCase().includes(q)) && (!fs || i.s === fs) && (!fb || i.b === fb) &&
    (!fy || i.d.startsWith(fy)) && (!fm || (fm === "none" ? !mark(i) : fm === "changed" ? i.k in marks : mark(i) === fm)));
  document.getElementById("list").innerHTML = shown.slice(0, LIMIT).map(i => {
    const m = mark(i);
    return `<div class="row${i.k in marks ? " changed" : ""}" data-k="${i.k}"><div class="marks">
      <button class="keep${m === "keep" ? " on" : ""}" data-m="keep">Keep</button>
      <button class="drop${m === "drop" ? " on" : ""}" data-m="drop">Drop</button></div>
      <div><div class="t">${BLANK ? "" : `<span class="sug ${i.s}">${i.s}</span> `}${i.f ? `<a href="${esc(i.f)}" target="_blank" rel="noopener">${esc(i.t)}</a>` : esc(i.t)}</div>
      <div class="m">${esc(i.d)} · ${esc(i.b)} · ${esc(i.p)} page${i.p === "1" ? "" : "s"} · ${esc(i.src)}${BLANK ? "" : " · " + esc(i.why)}</div></div>
      <textarea class="note" placeholder="Why (optional)" rows="1">${esc(notes[i.k] || "")}</textarea></div>`;
  }).join("") + (shown.length > LIMIT ? `<p>Showing the first ${LIMIT} of ${shown.length}; narrow the filters (a year or a board) to see the rest.</p>` : "");
  const counts = {keep: 0, drop: 0, none: 0};
  ITEMS.forEach(i => counts[mark(i) || "none"]++);
  document.getElementById("count").textContent = `${shown.length} shown · ${counts.keep} keep, ${counts.drop} drop, ${counts.none} unmarked`;
}
function setMark(k, m) {
  const it = ITEMS.find(i => i.k === k);
  const next = mark(it) === m ? "" : m;
  if (next === deflt(it)) delete marks[k]; else marks[k] = next;
  save(); draw(); if (cur !== null) fillModal();
}
document.getElementById("list").addEventListener("click", e => {
  const a = e.target.closest(".t a");
  if (a && !e.ctrlKey && !e.metaKey && !e.shiftKey && e.button === 0) {   // a plain click opens the review window
    e.preventDefault(); openAt(SHOWN.findIndex(i => i.k === a.closest(".row").dataset.k)); return;
  }
  const b = e.target.closest("button[data-m]"); if (!b) return;
  setMark(b.closest(".row").dataset.k, b.dataset.m);
});

// The review window: the thread over the list, with its marks, reason and previous/next
let cur = null;
const $ = id => document.getElementById(id);
function fillModal() {
  const it = SHOWN[cur]; if (!it) return;
  const m = mark(it);
  $("mtitle").textContent = it.t;
  $("mmeta").textContent = `${it.d} · ${it.b} · ${it.src} · ${cur + 1} of ${SHOWN.length}`;
  $("mkeep").classList.toggle("on", m === "keep"); $("mdrop").classList.toggle("on", m === "drop");
  if (document.activeElement !== $("mnote")) $("mnote").value = notes[it.k] || "";
  $("morig").href = it.x || it.f;
  $("mprev").disabled = cur <= 0; $("mnext").disabled = cur >= SHOWN.length - 1;
}
function openAt(i) {
  if (i < 0 || i >= SHOWN.length) return;
  cur = i; const it = SHOWN[cur];
  $("mnote").value = notes[it.k] || "";
  // (a viewer address differing only after "#" wouldn't reload the frame, so each thread gets its own)
  $("mframe").src = (it.f || "about:blank").replace("#", (it.f || "").startsWith("view.html") ? "&k=" + encodeURIComponent(it.k) + "#" : "#");
  fillModal(); $("modal").classList.add("open");
  document.querySelector(`.row[data-k="${it.k}"]`)?.scrollIntoView({block: "center"});
}
function closeModal() { $("modal").classList.remove("open"); $("mframe").src = "about:blank"; cur = null; }
$("mkeep").onclick = () => setMark(SHOWN[cur].k, "keep");
$("mdrop").onclick = () => setMark(SHOWN[cur].k, "drop");
$("mprev").onclick = () => openAt(cur - 1);
$("mnext").onclick = () => openAt(cur + 1);
$("mclose").onclick = closeModal;
$("modal").addEventListener("click", e => { if (e.target.id === "modal") closeModal(); });
$("mnote").addEventListener("input", e => {
  const k = SHOWN[cur].k;
  if (e.target.value.trim()) notes[k] = e.target.value; else delete notes[k];
  save();
  const row = document.querySelector(`.row[data-k="${k}"] .note`); if (row) row.value = e.target.value;
});
document.addEventListener("keydown", e => {
  if (cur === null) return;
  if (e.key === "Escape") { closeModal(); return; }
  if (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT") return;
  if (e.key === "ArrowRight") openAt(cur + 1);
  else if (e.key === "ArrowLeft") openAt(cur - 1);
  else if (e.key === "k" || e.key === "K") setMark(SHOWN[cur].k, "keep");
  else if (e.key === "d" || e.key === "D") setMark(SHOWN[cur].k, "drop");
});
document.getElementById("list").addEventListener("input", e => {     // the reason box saves as you type
  if (!e.target.classList.contains("note")) return;
  const k = e.target.closest(".row").dataset.k;
  if (e.target.value.trim()) notes[k] = e.target.value; else delete notes[k];
  save();
});
for (const id of ["q", "fs", "fm", "fb", "fy"]) document.getElementById(id).addEventListener("input", draw);
document.getElementById("exp").addEventListener("click", () => {
  const clean = v => String(v || "").replace(/[\\t\\r\\n]+/g, " ").trim();
  const tsv = "source\\tid\\tmark\\tsuggestion\\ttitle\\treason\\n" + ITEMS.map(i => `${i.src}\\t${i.k.slice(1)}\\t${mark(i)}\\t${i.s}\\t${i.t}\\t${clean(notes[i.k])}`).join("\\n") + "\\n";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([tsv], {type: "text/tab-separated-values"}));
  a.download = KEY.replace("review:", "") + "_marks.tsv"; a.click();
});
draw();
// An open tab keeps the page it loaded; if this file has been rebuilt since, say so (one marked an April Fools thread
// an old copy still offered, 30 Nov 2026)
fetch(location.pathname, {cache: "no-store"}).then(r => r.text()).then(t => {
  const m = t.match(/const BUILD = "([0-9]+)"/);
  if (m && m[1] !== BUILD) document.body.insertAdjacentHTML("afterbegin",
    '<div style="background:var(--unsure);color:#000;padding:8px 12px;border-radius:6px;margin-bottom:10px;font-weight:600">' +
    'This page has been rebuilt since you opened it. Reload it (your marks are kept) to see the current list.</div>');
}).catch(() => {});
</script>'''
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8', newline='\n').write(page)
open(os.path.join(os.path.dirname(out), 'view.html'), 'w', encoding='utf-8', newline='\n').write(viewer)
print(len(items), 'threads on', out, {s: sum(1 for i in items if i['src'].startswith(s[:4])) for s in ('2001-03', '2004+')})
