# The prototype of the /patch-notes section (owner, 30 Nov 2026): a landing page in the site's own look (light and
# dark, phone layout, search, filters) with every version as a timeline and the events between them; each version opens
# in place, and as a page of its own. The notes are in the site's own look too: usability first (owner, 30 Nov 2026,
# dropping the idea of Funcom's look of each era; the teal look stays with the patch forum).
#   python -I build_site.py HARVEST OUT
# Reads what plain_pages.py reads (and builds the plain pages again: it is imported for its text, so the prototype shows
# exactly the wording in text.html) and HARVEST/inventory/events.tsv. Writes OUT/index.html, OUT/sources.html,
# OUT/patches.html (every patch with notes by its number),
# OUT/v/<version>.html, OUT/s/<row>.html (share pages), OUT/data/notes.json. OUT/site.css, site.js and version.js are written by hand (version.js
# serves the version pages and, for its notes' link icons, the events page).
import sys, os, re, json, html, csv, collections
from html.parser import HTMLParser
harvest, out = sys.argv[1], sys.argv[2]
import hashlib
def asset(name):
    """A hand-written file's address with its own content's hash (site.css, site.js, version.js), so a browser holding
    the old one fetches the new one the moment it changes, never an old script or stylesheet against a new page (owner,
    4 Dec 2026: the Year filter's removal broke a cached site.js). Line endings don't count, so a Windows checkout that
    holds the files with CRLF hashes them the same. Missing: the build stops."""
    p = os.path.join(out, name)
    if not os.path.exists(p): sys.exit(f'build_site.py: stopped, {p} is missing (written by hand, kept in git)')
    with open(p, 'rb') as f: data = f.read().replace(b'\r\n', b'\n')
    return name + '?v=' + hashlib.sha1(data).hexdigest()[:8]
ASSET = {n: asset(n) for n in ('site.css', 'site.js', 'version.js')}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inputs import need
need(harvest, 'tags')
sys.argv = [sys.argv[0], harvest, os.path.join(harvest, 'plain')]
import plain_pages as P
from aoprof import PROF

esc, nice = P.esc, P.nice
os.makedirs(os.path.join(out, 'v'), exist_ok=True)
os.makedirs(os.path.join(out, 'data'), exist_ok=True)

def plain(t): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip()
def md_plain(t):
    t = re.sub(r'"([^"]+)":(?:https?:|email:|/)\S+?(?=[.,;)]?(?:\s|$))', r'\1', t)      # the launcher's "words":link
    t = P.STAR_BOLD.sub(r'\1', t.replace('**', ''))           # bold, in two stars or the launcher's one: the words only
    return re.sub(r'^' + P.MARK.pattern, '', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)).strip()

def snippet(v, n=170):
    j = P.J[v]
    own = [n for n in j['notes'] if not n['filed'].startswith('dated update')]
    C = P.CLEAN.get(v, {})
    first = next((k + 1 for k, n in enumerate(j['notes']) if not n['filed'].startswith('dated update')), None)
    if own and first in C:      # the cleaned notes: its shown lines, headings included, as the page shows them
        items = [md_plain(r['text'].replace('\\*', '\x00')).replace('\x00', '*') for r in C[first]['rows'] if r['kind'] != 'x']
        s = ' · '.join(x for x in items[:3] if len(x) > 3)
    elif own:
        text = own[0]['text'].split('\n')[P.lead_lines(own[0]['text'], v, own[0]['date']):]      # without Funcom's "Patch Date: ..."
        items = [md_plain(r[3]) for r in P.tidy('\n'.join(text)) if r[3].strip()]      # as the notes show
        s = ' · '.join(x for x in items[:3] if len(x) > 3)
    elif v in P.LINES: s = md_plain(P.LINES[v]['text'])
    else:
        later = j['notes']
        first = next((r for r in C.get(1, {}).get('rows', []) if r['kind'] != 'x'), None)      # the cleaned notes, where there are
        s = (md_plain(first['text'].replace('\\*', '\x00')).replace('\x00', '*') if first else
             md_plain((P.tidy(later[0]['text']) or [[0, 0, 0, '']])[0][3]) if later else '')      # as the notes show
    return s[:n] + ('…' if len(s) > n else '')

# A one-line row shows a date only for a series name the live servers skipped (14.2 went live as 14.2.1: "on or before"
# that day, as 12.0 before 12.1; owner, 1 Dec 2026), never for a number not shown to exist (13.3, 14.3)
def dated_line(v): return P.LINES.get(v, {}).get('kind') == 'series name' and bool(P.J[v]['date'])
def date_short(v):
    j = P.J[v]
    if not j['date']: return ''
    r = P.LINES.get(v, {})
    fmt = 'about {d}' if (r.get('date_note') or '').startswith('estimate') else P.DATE_SHORT.get(j['date_from'].split(', ')[-1], '{d}')
    # the date column shows plain dates, for reading (owner, 1 Dec 2026: no "by", no tilde; "if someone wants to correct
    # a date they can"); the version's own page says how its date is known (its Date line, or a Source line "posted"
    # that day, or its own line giving the day). The one exception is the first row, 11.0, "by 11 June 2001": its own day
    # isn't known at all
    if fmt.startswith('by ') and v == '11.0': return fmt.format(d=nice(j['date']))
    fmt = '{d}'
    return fmt.format(d=nice(j['date']))

events = list(csv.DictReader(open(os.path.join(harvest, 'inventory', 'events.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
def event_date(e, column=False):
    # "year": shown as the year alone, sorted by its date (owner, 4 Dec 2026: the AI emulator event as "2026", last in its year)
    if e['certainty'].startswith('year'): return e['date'][:4]
    if e['certainty'].startswith('month'): return nice(e['date']).split(' ', 1)[1]          # "November 2013"
    # known from a later report: "by" in prose, a plain date in the timeline's date column like the versions' (owner, 1 Dec 2026)
    if e['certainty'].startswith('by'): return ('' if column else 'by ') + nice(e['date'])
    return nice(e['date'])
shown = [v for v in P.order if P.LINES.get(v, {}).get('show', 'page') in ('page', 'list') or v in P.PAGE]
shown = [v for v in shown if P.LINES.get(v, {}).get('show') != 'hidden' and not P.LINES.get(v, {}).get('show', '').startswith('under:')]

# An event follows the version it is placed after; if that version isn't a row of its own (a test build listed under its
# release, as 12.6.3 under 12.6), it follows the nearest earlier version that is, so no event is ever lost
# An event on the same day as the version it belongs to comes right after that version (owner, 1 Dec 2026: the patch
# first, then what came with it), so Steps of Madness follows 12.9 rather than standing before it.
EV_AFTER = {}
for e in events:
    a = e['after']
    if e['page'] in shown and P.J[e['page']]['date'] == e['date']:
        a = e['page']
    if a and a not in shown:
        if a not in P.order: print('event placed after an unknown version:', a, e['marker'])
        earlier = [v for v in P.order[:P.order.index(a)] if v in shown] if a in P.order else []
        a = earlier[-1] if earlier else ''
    # and it never stands before a version dated on or before its own day (owner, 1 Dec 2026: the Condemned Subway raid
    # opened with 18.8.54, so it follows it; Lost Eden follows 17.0): it moves down past the rows that follow at once
    # and are no later, but no further, so a mis-dated version further on can't pull it out of place
    if a in shown:
        k = shown.index(a)
        while k + 1 < len(shown) and P.J[shown[k + 1]]['date'] and P.J[shown[k + 1]]['date'] <= e['date']:
            k += 1
        a = shown[k]
    EV_AFTER.setdefault(a, []).append(e)
# the version page each event is listed on (the version it follows on the timeline), for the events page's link back
EV_VER = {e['marker']: v for v, es in EV_AFTER.items() if v for e in es}
# an event's id, from its name: on the timeline (ev-...), on the events page and in links to it from the version pages
def ev_slug(m): return re.sub(r'[^a-z0-9]+', '-', m.lower()).strip('-')[:60].rstrip('-')
# two names that begin alike would share an id, and a link to the second would open the first (code review of #10)
_same = [k for k, n in collections.Counter(ev_slug(e['marker']) for e in events).items() if n > 1]
if _same: sys.exit('build_site.py: events whose names give the same id: ' + ', '.join(_same))

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&display=swap">')
TAGLINE = 'The history of Anarchy Online told through its patch notes and major events.'
def preview(title, desc=TAGLINE, name=None):
    """What a shared link shows (owner, 2 Dec 2026), as the other sections' pages have. The card mirrors the page's
    header (owner, 3 Dec 2026): the small line is the trail ("Anarchaeology / Timeline"), the title the page's own name
    read from the page title ("Anarchy Online 14.2.1 - Timeline - Anarchaeology"), or given: a patch's "Patch 14.2.1"
    (owner, 8 Dec 2026: a bare number said little in a chat), an event's title.
    Its text is the section's line, or the patch's or event's own (owner, 8 Dec 2026: Discord shows a card for every
    link anyway, so make it say what was linked): card_patch, card_event."""
    parts = title.split(' - ')
    site, name = ('Anarchaeology', 'Timeline') if len(parts) <= 2 else ('Anarchaeology / Timeline', name or parts[0].removeprefix('Anarchy Online '))
    return (f'<meta name="description" content="{esc(desc)}"><meta property="og:type" content="website">'
            f'<meta property="og:site_name" content="{esc(site)}"><meta property="og:title" content="{esc(name)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="https://anarchaeology.github.io/logo.png">'
            f'<meta name="twitter:card" content="summary"><meta name="theme-color" content="{CARD_COLOR}">')
from forum_skin import CARD_COLOR       # the card's stripe, the same on the forum's pages (forum_skin.py says why)
def head(title, depth, extra='', desc=TAGLINE, name=None):
    up = '../' * depth
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title>{preview(title, desc, name)}<link rel="icon" type="image/png" href="https://anarchaeology.github.io/favicon.png">{FONTS}'
            f'<link rel="stylesheet" href="{up}{ASSET["site.css"]}">{extra}</head>')
# A card's text: the date, then the start of the notes or the note, cut at a word near CARD_CHARS (Discord shows about
# 350 characters; a short card takes less room in a chat). A patch's: its date and its first lines, as its timeline row
# shows them; an event's: its date and the start of its note, without the links' "(saved copy)" asides.
CARD_CHARS = 160
def _cut(s, n=CARD_CHARS):
    s = re.sub(r'\s+', ' ', s).strip()
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(' ,;:·—-(') + '…'
def card_patch(v):
    return ' · '.join(x for x in (date_short(v), _cut(snippet(v, 10 ** 6))) if x)
def card_event(e):
    note = re.sub(r'\s*\(\[[^\]]+\]\([^)\s]+\)\)', '', EV_SRC.get(e['marker'], ''))      # "(saved copy)", "(forum)": links alone
    return ' · '.join(x for x in (event_date(e), _cut(md_plain(note))) if x)
# The masthead, the same in every section of the site: the logo two lines tall, beside the trail and the page's name,
# then one line under it (owner, 3 Dec 2026). Site-relative links, so a local preview of the whole site stays local.
def masthead(name, line, more=''):
    return ('<a class="mark" href="/" aria-label="Anarchaeology, the front page"><img src="/logo.png" alt="" width="64" height="64"></a>'
            f'<h1><span class="trail"><a href="/">Anarchaeology</a> <span class="sep">/</span>{more}</span> {name}</h1>{line}')
# a page of the section other than the timeline: Anarchaeology / Timeline / its short name, and its line under it
# (owner, 3 Dec 2026: short names, "Sources" and "Events", so every page has the same header)
def text_top(name, line, timeline='./'):
    return ('<header class="top"><div class="wrap masthead">'
            + masthead(f'<span class="page">{esc(name)}</span>', f'<p class="lede">{line}</p>', f' <a href="{timeline}">Timeline</a> <span class="sep">/</span>')
            + '</div></header>')

# --- each version's own page ---
# Forum threads about each version, linked out to where they live (thread_links.py writes data/forum_links.json)
_fl = os.path.join(out, 'data', 'forum_links.json')
FORUM = json.load(open(_fl, encoding='utf-8')) if os.path.exists(_fl) else {}
# threads about a number with no page of its own go to the page that covers it: a series name to its live release
# (14.2 -> 14.2.1, the line's own link), a test build to the version it is listed under (12.6.3 -> 12.6)
for _v, _r in P.LINES.items():
    _to = (_r['show'][6:] if _r['show'].startswith('under:') else _r['show'][3:] if _r['show'].startswith('on:') else
           (re.search(r'\]\(([\d.]+)\)', _r['text']) or [None, None])[1] if _r['show'] == 'list' and _r['kind'] == 'series name' else None)
    if _to and _v in FORUM:
        _have = {x[1] for x in FORUM.get(_to, [])}
        FORUM[_to] = sorted(FORUM.get(_to, []) + [x for x in FORUM[_v] if x[1] not in _have], key=lambda x: -x[2])
FORUM_SHOWN = 8
PROF_LEAD = "Each profession's forum thread on the changes:"     # (also the events page's note)
# An event's threads (thread_links.py: data/event_links.json): the Timeline forum's bar places those threads on the event,
# so its note names them (checked below); a list by profession (the 18.7 rebalance) is shown under its note, and first in
# its version's list of threads.
_el = os.path.join(out, 'data', 'event_links.json')
EVENT_LINKS = json.load(open(_el, encoding='utf-8')) if os.path.exists(_el) else {}
def prof_threads(v):
    """the threads by profession of an event that version v's page lists (as EV_AFTER places it, not its page column:
    code review, 8 Dec 2026): [[title, link, posts, profession], ...], or []"""
    for e in EV_AFTER.get(v, []):
        ls = EVENT_LINKS.get(e['marker'], [])
        if ls and all(x[3] in PROF for x in ls): return ls
    return []
def forum_html(v):
    ts = sorted(FORUM.get(v, []), key=lambda x: (x[3], -x[2]))        # oldest first (owner, 2 Dec 2026), as the letters
    # with the day it was started (owner, 2 Dec 2026): some are far from the patch, and a reader after the talk of the time
    # can tell, as in the letters' list
    li = lambda x, pre='': (f'<li>{pre}<a href="{esc(x[1])}">{esc(x[0])}</a> <span class="why">' + (f'{esc(nice(x[3]))} · ' if x[3] else '')
                            + f'{x[2]} post{"" if str(x[2]) == "1" else "s"}</span></li>')
    # the rebalance's page lists each profession's thread first, every profession, the ones with no thread too (owner,
    # 8 Dec 2026), as the event's note does (every thread of a profession with two); the other threads follow, folded
    profs, lead = prof_threads(v), ''
    if profs:
        when = {x[1]: x[3] for vv in FORUM.values() for x in vv}       # the day each was started, from any version's list
        up = lambda u: u if re.match(r'(?:[a-z]+:|/)', u) else '../' + u
        def one(x):
            if not when.get(up(x[1])): sys.exit(f"build_site.py: {v}: the {x[3]} thread {x[1]} is on no version's list, so it has no start date")
            return li([x[0], up(x[1]), x[2], when[up(x[1])]], f'<span class="why">{esc(x[3])}:</span> ')
        rows_ = [r_ for p_ in sorted(PROF) for r_ in ([one(x) for x in profs if x[3] == p_]
                 or [f'<li class="none"><span class="why">{esc(p_)}: not found</span></li>'])]
        lead = f'<p class="why">{esc(PROF_LEAD)}</p><ul>' + ''.join(rows_) + '</ul>'
        mine = {up(x[1]) for x in profs}
        ts = [x for x in ts if x[1] not in mine]
    if not ts and not lead: return ''
    shown = 0 if lead else FORUM_SHOWN
    items = f'<ul>{"".join(li(x) for x in ts[:shown])}</ul>' if ts[:shown] else ''
    more = (f'<details><summary class="why">{len(ts) - shown} more thread{"" if len(ts) - shown == 1 else "s"}</summary><ul>'
            + ''.join(li(x) for x in ts[shown:]) + '</ul></details>') if len(ts) > shown else ''
    return f'<section class="forum-links"><h2>On the forum</h2>{lead}{items}{more}</section>'

# How the version's date is known, in a grey line of its own under the notes' Source line, or at the foot of the notes
# where there is none: the header shows the date alone, as the timeline does (owner, 6 Dec 2026: the explanation beside it
# was too obtrusive). "The date of 13 June 1999 is the day ..." names the date, so nothing is ambiguous (not "The
# date:", which made two colons beside an estimate's: owner). Left out where the page says it already: a Source line
# "posted" that day, or the version's own line giving the date.
def date_line(v):
    j = P.J[v]
    if not j['date']: return ''
    w = P.date_why(v, j['date_from'].split(', ')[-1]).replace('the day Funcom moved it to,', 'the day Funcom moved its release to,')
    if w.startswith('estimate: '): w = 'is an estimate: ' + w[len('estimate: '):]
    elif w.startswith('from several sources'): w = 'comes ' + w
    elif w.startswith('the '): w = 'is ' + w
    else: sys.exit(f'build_site.py: {v}: a date explanation with no wording for its Date line: {w}')
    return f'The date of {nice(j["date"])} ' + w.replace('this day', 'that day') + ('' if w.endswith('.') else '.')
def notes_html(v):
    body = P.version_body(v)
    if body and body[0].startswith('<p class="date">'): body = body[1:]          # the date goes in the bar above
    if P.J[v]['date']:
        # the Date line right under the Source line of the version's own notes (the first: a later update, a client build
        # or a folded copy has its own after it); with none, after the version's own line, before any later updates
        plain = lambda x: re.sub(r'<[^>]+>', '', html.unescape(x))
        day = re.compile(r'(?<!\d)' + re.escape(nice(P.J[v]['date'])) + r'(?!\d)')     # not "1 June" inside "21 June"
        later = next((i for i, x in enumerate(body) if x.startswith('<h2 class="later">')), len(body))
        src = next((i for i, x in enumerate(body[:later]) if x.startswith('<p class="src">')), None)
        if src is not None:
            at, said = src + 1, re.search(r'posted ' + day.pattern, plain(body[src]))    # "posted 12 June 2007": that day
        else:
            at, said = later, not own_notes(v) and day.search(plain(' '.join(body[:later])))   # "on 4 September 2003 ..."
        if not said: body = body[:at] + [f'<p class="src dateline">{esc(date_line(v))}</p>'] + body[at:]
    return '\n'.join(src_folds(v, body))
# The Source line and the Date line under it start folded (owner, 8 Dec 2026: on a phone they took room under the notes,
# and most readers don't need them), one fold for each run of them, named for what it holds. The fold carries the class
# "src" too, so the timeline's copy of the notes still leaves the whole of it out (_without, below).
def src_folds(v, body):
    out_, run = [], []
    def close():
        if not run: return
        has = {'dateline' in x[:30] for x in run}
        name = 'Source and date' if has == {True, False} else 'Date' if True in has else 'Source'
        out_.append(f'<details class="src"><summary>{name}</summary>' + ''.join(run) + '</details>'); run.clear()
    for x in body:
        if x.startswith('<p class="src'):
            if not x.endswith('</p>') or x.count('<p') != 1: sys.exit(f'build_site.py: {v}: a Source line that is not one paragraph')
            run.append(x)
        else: close(); out_.append(x)
    close()
    return out_

# A version without notes of its own is marked before its line, so it isn't taken for notes: "No notes" (a version that
# came out, with the archive's line about it), "Not released" (a number never live: 13.3, or 14.2, whose release was 14.2.1)
BADGE = {'page': 'No notes', 'line': 'Not released'}
def own_notes(v): return any(not n['filed'].startswith('dated update') for n in P.J[v]['notes'])

ALL = [v for v in P.order if v in P.PAGE]

# --- the cleaned notes say what Funcom's say (owner, 5 Dec 2026): each cleaned line's words, joined lines and parts
# together, are the scraped line's words, apart from the corrections listed in clean/corrections.tsv (version, line,
# before, after, kind, decision; only "accepted" ones count). Capitals, punctuation, marks and link addresses aside.
def _words(t):
    t = re.sub(r'\]\([^)]*\)', ' ', t)
    t = re.sub(r'":(?:https?:|email:|/)\S+', ' ', t)
    t = re.sub(r'https?://\S+', ' ', t)
    return re.findall(r'[a-z0-9]+', t.lower())
_corr = os.path.join(harvest, 'notes', 'clean', 'corrections.tsv')
CORR = collections.defaultdict(list)
if os.path.exists(_corr):
    for r in csv.DictReader(open(_corr, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
        if r.get('decision') == 'accepted': CORR[(r['version'], r['line'])].append((r['before'], r['after']))
_bad = []
for v, sets in P.CLEAN.items():
    if v not in P.J: _bad.append(f'{v}: a cleaned file for a version with no notes'); continue
    for si, C in sets.items():
        if si > len(P.J[v]['notes']): _bad.append(f'{v} set {si}: no such set'); continue
        # the set's words in order, the scraped lines (less their list marks, with the accepted corrections) against
        # the cleaned lines: a sentence's end that moved to the line before (11.1's 1/26) still lines up
        raw = P.J[v]['notes'][si - 1]['text'].split('\n')
        want, where, start = [], [], {}
        for k, l in enumerate(raw):
            w = _words(re.sub(r'^\s*' + P.MARK.pattern, '', l.strip()))
            start[f'{si}/{k + 1}'] = len(want); want += w; where += [f'{si}/{k + 1}'] * len(w)
        # a correction, word for word, from its line on (its words may run on into a line joined to it, and the cleaned
        # file writes links and bold its own way, so it is matched as words, not as text)
        # (from the set's end back, so a fix that changes the number of words doesn't move the lines before it)
        for (cv, cl), fixes in sorted(((k, f) for k, f in CORR.items() if k[0] == v and k[1].startswith(f'{si}/')),
                                      key=lambda kf: -start.get(kf[0][1].split('.')[0], 0)):
            for b, a in fixes:
                bw, aw, s0 = _words(b), _words(a), start.get(cl.split('.')[0], 0)
                k = next((i for i in range(s0, len(want) - len(bw) + 1) if want[i:i + len(bw)] == bw), None)
                if k is None or not bw: _bad.append(f'{v} {cl}: correction "{b}" not found in the scraped words'); continue
                want[k:k + len(bw)] = aw; where[k:k + len(bw)] = [where[k]] * len(aw)
        got = [x for r in C['rows'] for x in _words(r['text'].replace('\\*', ' '))]
        # and each line where it belongs (code review of #12: in order is not enough, a shifted or swapped id would
        # pass): its words come from the scraped lines its id and joined ids name, or from the start of the line
        # after them (a sentence's end moved up, as 11.1's 1/26 took 1/27's first words); no id twice, none unknown
        if got == want:
            seen, k = set(), 0
            for r in C['rows']:
                if r['id'] in seen: _bad.append(f'{v} {r["id"]}: the same id twice'); continue
                seen.add(r['id'])
                mine = [r['id'].split('.')[0]] + [a.split('.')[0] for a in r['also']]
                nums = [int(x.split('/')[1]) for x in mine]
                if any(not 0 < n <= len(raw) for n in nums): _bad.append(f'{v} {r["id"]}: no such line in the scraped notes'); continue
                ok = set(mine) | {f'{si}/{max(nums) + 1}'}
                n = len(_words(r['text'].replace('\\*', ' ')))
                came = set(where[k:k + n]); k += n
                if came - ok or (n and mine[0] not in came and not came <= {f'{si}/{max(nums) + 1}'}):
                    _bad.append(f'{v} {r["id"]}: its words are from scraped line {", ".join(sorted(came))}, not from its own id')
        if got != want:
            k = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
            at = where[min(k, len(where) - 1)] if where else f'{si}/?'
            _bad.append(f'{v} near {at}: the cleaned words differ from the scraped ones: '
                        f'{" ".join(got[max(0, k - 3):k + 6])!r} / {" ".join(want[max(0, k - 3):k + 6])!r}')
if _bad:
    print('\n'.join(_bad[:40]))
    sys.exit(f'build_site.py: {len(_bad)} cleaned lines don\'t match the notes (HARVEST/notes/clean)')
print('cleaned notes: checked against the scraped words,', sum(len(C['rows']) for sets in P.CLEAN.values() for C in sets.values()), 'lines')
# an event follows a row with a page of its own, the page that lists it (code review of #10: a row shown only as a
# line would leave it on no page, and the events page linking to a page never written)
_nopage = [f"{e['marker']} (after {a})" for a, es in EV_AFTER.items() if a and a not in ALL for e in es]
if _nopage: sys.exit('build_site.py: events placed after a row with no page of its own: ' + '; '.join(_nopage))

# --- one line of a version's notes, named by quoting it (owner, 2 Dec 2026): the line's number is a place and shifts when
# the notes are edited, so the data holds the words and the build finds the line
LINES_OF = {}
def line_list(v):
    if v not in LINES_OF:
        LINES_OF[v] = [(m.group(2), norm(plain(m.group(3)))) for m in
                       re.finditer(r'(?s)<(li|p|h4)[^>]*? data-l="(\d+/\d+(?:\.\d+)?)"[^>]*>(.*?)</\1>', notes_html(v))] if v in P.PAGE else []
    return LINES_OF[v]
def norm(t): return re.sub(r'[^a-z0-9]+', ' ', html.unescape(t).lower()).strip()
def line_hits(v, quote): return [(i, t) for i, t in line_list(v) if norm(quote) in t]
for e in events:        # "v/17.8 additional tab called 'social'": the version's page at that line
    m = re.fullmatch(r'v/([\d.]+) (.+)', e.get('link') or '')
    if not m: continue
    hit = line_hits(*m.groups())
    if len(hit) != 1: sys.exit(f'{len(hit)} lines of {m.group(1)} match the event "{e["marker"]}": {m.group(2)}')
    e['link'] = f'v/{m.group(1)}.html#{hit[0][0]}'

# The developers' letters (dev_letters.py: data in HARVEST/inventory/dev_letters.tsv), each on the page of the version
# live the day it was posted (owner, 1 Dec 2026: by date; a letter often looks ahead to the next patch)
LETTERS = collections.defaultdict(list)
_dl = os.path.join(harvest, 'inventory', 'dev_letters.tsv')
_dated = [(P.J[v]['date'], i, v) for i, v in enumerate(ALL) if P.J[v]['date']]
for r in csv.DictReader(open(_dl, encoding='utf-8'), delimiter='\t') if os.path.exists(_dl) else []:
    live = [x for x in _dated if x[0] <= r['date']]
    if live: LETTERS[max(live)[2]].append(r)
def letters_html(v):
    ls = sorted(LETTERS.get(v, []), key=lambda r: r['date'])
    if not ls: return ''
    li = lambda r: (f'<li><a href="{esc(("../" + r["link"]) if r["link"].startswith("t/") else r["link"])}">{esc(r["title"])}</a> '
                    f'<span class="why">{"by " if r["how"].startswith(("first saved", "month")) else ""}{esc(nice(r["date"]))}</span></li>')
    return f'<section class="forum-links"><h2>From the developers</h2><ul>{"".join(li(r) for r in ls)}</ul></section>'
# the timeline's foot: every patch with notes by its number (owner, 8 Dec 2026), the two pages on where it all comes
# from, the Timeline forum, every line of the notes as a CSV, and the source code on GitHub, with
# the arrow the site uses for a link that leaves it (owner, 5 Dec 2026: on the timeline itself, not its other pages)
def foot(up=''):
    sep = '<span class="sep" aria-hidden="true"> ·&nbsp;</span>'
    return (f'<footer class="wrap foot"><a href="{up}patches.html">All patches</a>{sep}'
            f'<a href="{up}sources.html">Sources</a>{sep}<a href="{up}events.html">Events</a>{sep}'
            f'<a href="{up}forum/index.html">Timeline forum</a>{sep}'
            # every line of the notes in one table, for a reader (or an agent) working through them all (owner, 6 Dec 2026)
            f'<a href="{up}data/patch-notes.csv">All patch notes (CSV)</a>{sep}'
            '<a href="https://github.com/Anarchaeology/timeline">GitHub<span aria-hidden="true">&nbsp;↗</span></a></footer>')
# the left and right arrow keys step to the previous and next version (owner, 1 Dec 2026), as the header's links and the
# pinned bar's do (the bar's copies have no rel, so these find the header's); not with a modifier key held, and not
# while typing in a box
ARROWS = ('<script>addEventListener("keydown",e=>{if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.defaultPrevented)return;'
          'const t=document.activeElement;if(t&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable))return;'
          'const r=e.key==="ArrowLeft"?"prev":e.key==="ArrowRight"?"next":"";const a=r&&document.querySelector("a[rel="+r+"]");'
          'if(a){e.preventDefault();location.href=a.href}})</script>')
for f in os.listdir(os.path.join(out, 'v')):        # a version folded into another (12.5.1) leaves no page behind
    if f.endswith('.html') and f[:-5] not in ALL: os.remove(os.path.join(out, 'v', f))
for v in ALL:
    i = ALL.index(v)
    prev_v, next_v = (ALL[i - 1] if i else None), (ALL[i + 1] if i + 1 < len(ALL) else None)
    j = P.J[v]
    date = esc(date_short(v))          # the date alone, as on the timeline; how it is known: date_line, under the notes
    # the events of the version's stretch of the timeline, the ones that follow it there (owner, 5 Dec 2026: what happened
    # while it was live), each by its title and date, linked to its note on the events page, where the people, tools and
    # events the timeline doesn't name get their mention; no separate line written for the page any more
    evs = ''.join(f'<p class="event-line{" staff" if e.get("kind") == "staff" else ""}"><span class="dot"></span>'
                  f'<span class="when">{esc(event_date(e))}</span> <a href="../events.html#{ev_slug(e["marker"])}">{esc(e["marker"])}</a></p>'
                  for e in EV_AFTER.get(v, []))
    # in one block, dates in a column of their own so the titles line up, below the bar, above the notes and the grey
    # lines over them (owner, 5 Dec 2026: the bar had too much going on); the timeline shows its own events, not these
    if evs: evs = f'<div class="events">{evs}</div>'
    nav = (f'<nav class="prevnext">' + (f'<a href="{esc(prev_v)}.html" rel="prev">← {esc(prev_v)}</a>' if prev_v else '<span></span>')
           + (f'<a href="{esc(next_v)}.html" rel="next">{esc(next_v)} →</a>' if next_v else '') + '</nav>')
    badge = '' if own_notes(v) else f' <span class="badge">{BADGE["page"]}</span>'
    # the version number as the page's name, its date as the line under it: no big "Anarchy Online" title (owner, 1 Dec 2026)
    bar = (f'<header class="bar"><div class="wrap"><div class="masthead">'
           + masthead(f'<span class="page">{esc(v)}</span>', f'<p class="date">{date}{badge}</p>', ' <a href="../">Timeline</a> <span class="sep">/</span>')
           + f'</div>{nav}</div></header>')
    page = (head(f'Anarchy Online {v} - Timeline - Anarchaeology', 1, desc=card_patch(v), name=f'Patch {v}')
            + f'<body class="version">{bar}<main class="wrap">{evs}<div class="notes" id="notes">{notes_html(v)}</div>{letters_html(v)}{forum_html(v)}</main>{ARROWS}<script src="../{ASSET['version.js']}" defer></script></body></html>')
    open(os.path.join(out, 'v', f'{v}.html'), 'w', encoding='utf-8', newline='\n').write(page)

# --- the landing page: the timeline, rendered here; site.js filters, searches and opens versions in place ---
# A version dated only by a late saved copy (13.2.1, "by 28 October 2007") is listed in the year of its neighbours:
# its year can't be later than the next version with a firm date
ESTIMATE = ('saved by', 'on or before', 'first post', 'test thread')
def firm(v): return P.J[v]['date'] and P.J[v]['date_from'].split(', ')[-1] not in ESTIMATE
YEAR = {}
nxt = None
for v in reversed(shown):
    y = P.J[v]['date'][:4]
    if firm(v): nxt = y
    YEAR[v] = min(y, nxt) if (y and nxt) else (y or nxt or '')
# (EVENT_LINKS, an event's threads, is read above with the version pages' lists of threads)
for _k in EVENT_LINKS:
    if not any(e['marker'] == _k for e in events): print('event threads for an unknown event:', _k)
# the icons at a row's end: a page of ours (a version's page, an event's note), and the row's own link
def icon(d): return ('<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path d="' + d + '" fill="none" stroke="currentColor" '
                     'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
PAGE_ICON = icon('M4 2h5.5L12 4.5V14H4ZM6.5 7h3M6.5 10h3')
# the mark on a row that opens, at its left, turning down while it is open (owner, 6 Dec 2026: a new reader clicked an
# event, which didn't open then, and took it that no row did); a version that is a line alone has none, nothing to open
CHEV = ('<span class="chev" aria-hidden="true"><svg viewBox="0 0 16 16" width="11" height="11"><path d="M6 3.5 10.5 8 6 12.5" '
        'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></span>')
LINK_ICON = icon('M6.5 9.5a3 3 0 0 0 4.2 0l2.3-2.3a3 3 0 0 0-4.2-4.2L7.7 4.1M9.5 6.5a3 3 0 0 0-4.2 0L3 8.8A3 3 0 0 0 7.2 13l1.1-1.1')
# a link to a row of the timeline, left of the row's own icon, shown while the pointer is on the row's own line, and on
# a phone on an opened version or event (owner, 6 Dec 2026; site.css):
# a click copies it (site.js). The row alone, not the search the page was opened with; not a tab stop
# until shown (site.js gives an opened row's one back to the keyboard; an event's too, since events open: 6 Dec 2026)
# (named, as the pop-out is: code review of #13). The link is the row's share page, s/<row>.html, which sends a reader on
# to "./#<row>" and gives a chat app the row's own card (owner, 8 Dec 2026: Discord drops the part after "#", so every
# "./#..." link showed the timeline's card); see SHARE below
def row_link(frag, name):
    return (f'<a class="rowlink" href="s/{esc(frag)}.html" tabindex="-1" title="Copy a link to {name}" '
            f'aria-label="Copy a link to {name}">{LINK_ICON}</a>')
# --- links to our own copies (owner, 5 Dec 2026) -----------------------------------------------------------------------
# A link on the timeline's own pages (the timeline, the events page, the version pages) to an individual posting we host
# (a forum thread, an article, a letter, a Community News issue) goes to our copy, not the Wayback Machine or the original
# address: the thread pages keep the outside link ("The saved copy", "the original"). List pages and other sites, which
# we don't host, keep their outside links. Funcom forum threads still linked outside (old forum and forums.funcom.com) are
# listed at the end of the build. A last pass over the finished pages catches the links in the notes; the rebalance's
# list of threads resolves its own before it is drawn.
import html as _html
_FORUMS = os.path.join(os.path.dirname(os.path.abspath(harvest)), '..', 'anarchaeology-forums', 'thread')
if not os.path.isdir(os.path.join(out, 't')):
    sys.exit('build_site.py: no thread pages in ' + os.path.join(out, 't') + ': run thread_links.py first (build_all.py does)')
def _key(u):
    u = _html.unescape(u).split('#', 1)[0]
    u = re.sub(r'^https?://web\.archive\.org/web/[^/]+/', '', u)
    u = re.sub(r'^www\.', '', re.sub(r'^https?://', '', u))
    u = re.sub(r'^([^/]*):80/', r'\1/', u)
    m = re.match(r'(?i)forums?(?:-archive)?\.anarchy-online\.com/showthread\.php\?(.*)', u)
    if m:                                     # ?123-slug/page2, ?t=123&page=2, ?s=…&threadid=123, ?p=456 (a post)
        q = m.group(1)
        t = re.search(r'(?:^|&)(?:t|threadid)=(\d+)', q) or re.match(r'(\d+)', q)
        if t:
            pg = re.search(r'/page(\d+)|&page=(\d+)', q)
            return ('thread', t.group(1), int(pg.group(1) or pg.group(2)) if pg else 1)
        p = re.search(r'(?:^|&)p=(\d+)', q)
        if p: return ('post', p.group(1))
    # the site's own forum archive (anarchaeology.github.io/forums/thread/3897.html, -2 for page 2): the same thread, so
    # a link to it goes to the Timeline forum's copy where there is one (owner, 6 Dec 2026: an event's note links the
    # copy its timeline row did, the one with the bar back to the timeline)
    m = re.match(r'(?i)anarchaeology\.github\.io/forums/thread/(\d+)(?:-(\d+))?\.html$', u)
    if m: return ('thread', m.group(1), int(m.group(2) or 1))
    # the beta forum of 2001 (aoforums.funcom.com, also reached as r101.d1.funcom.com), the archive's l pages: a numbering
    # of its own, so a kind of its own (the l lowercase only: L is another kind of page here; code review of #43)
    m = re.match(r'(?i:anarchaeology\.github\.io)/forums/thread/l(\d+)(?:-(\d+))?\.html$', u)
    if m: return ('lthread', m.group(1), int(m.group(2) or 1))
    m = re.match(r'(?i)(?:aoforums\.funcom\.com|r101\.d1\.funcom\.com)/(?:showthread|printthread)\.php\?(?:.*?[&;])?threadid=(\d+)', u)
    if m: return ('lthread', m.group(1), 1)
    m = re.match(r'(?i)forums\.funcom\.com/t/(?:[^/]+/)?(\d+)(?:/(\d+))?', u)
    if m: return ('topic', m.group(1), int(m.group(2) or 1))           # forums.funcom.com/t/slug/ID/N: post N of topic ID
    m = re.search(r'func_id=(\d+)', u)
    if m and 'anarchy-online.com' in u: return ('func', m.group(1))
    host, _, rest = u.partition('/')
    return ('url', host.lower() + '/' + rest.rstrip('/'))
# a hosted page's kind, from its name: one numbering for the vBulletin forum's threads (O 2001-03, F 2004-15, L older
# copies), others for forums.funcom.com topics (N) and Funcom's articles (A...): a bare number means nothing across kinds
def _ns(f): return 'Tl' if f[:2] == 'Ol' else 'T' if f[:1] in 'FOL' else 'N' if f[:1] == 'N' else 'A'     # (Ol: the 2001 beta forum's)
_OWN, _POSTS, _IDS = {}, {}, {}
# a beta-forum copy's posts in order, its pages in turn: (page, the post's anchor or None; a thread saved from its printed
# view has few post ids)
_ORDER = collections.defaultdict(list)
def _pnum(f): m = re.search(r'-(\d+)\.html$', f); return int(m.group(1)) if m else 1
for _f in sorted((f for f in os.listdir(os.path.join(out, 't')) if f.endswith('.html')), key=lambda f: (re.sub(r'(-\d+)?\.html$', '', f), _pnum(f))):
    _s = open(os.path.join(out, 't', _f), encoding='utf-8').read()
    _m = re.search(r'<a href="([^"]+)">(?:The saved copy|the original|The original)</a>', _s)
    # only a thread's first page stands for the thread: every page carries the same "saved copy" link (code review of #8)
    if _m and _pnum(_f) == 1:
        _k = _key(_m.group(1))
        _OWN.setdefault(_k[:2] + (1,) if _k[0] in ('thread', 'topic', 'lthread') else _k, 't/' + _f)
    _ids = re.findall(r'\bid="(p[\d-]+)"', _s)
    _IDS['t/' + _f] = set(_ids)
    if _f.startswith('Ol'):
        _ORDER[re.sub(r'(-\d+)?\.html$', '', _f)] += [('t/' + _f, _a.group(1)) for _a in
                                                      re.finditer(r'<article class="[^"]*\bpost\b[^"]*"(?: id="(p[\d-]+)")?', _s)]
    for _p in _ids: _POSTS.setdefault((_ns(_f), _p[1:]), 't/' + _f)
# each saved post's page on the forum, as thread_links.py read it (data/post_pages.json: {page name: [[post id, page]]})
_pp = os.path.join(out, 'data', 'post_pages.json')
_PAGEOF = json.load(open(_pp, encoding='utf-8')) if os.path.exists(_pp) else {}
def _base(t): return re.sub(r'^t/|(-\d+)?\.html$', '', t)
def _own(u, up):
    """our copy of address u as a link from a page `up` folders down, or None (then the link stays as it was)"""
    k = _key(u); frag = u.split('#', 1)[1] if '#' in u else ''
    if frag and not re.match(r'(?:post|p)\d+$', frag): return None     # an anchor of the original page's own: keep it
    t = None
    if k[0] in ('thread', 'topic', 'lthread'): t = _OWN.get(k[:2] + (1,))
    elif k[0] == 'post': t = _POSTS.get(('T', k[1])); frag = 'p' + k[1]
    else: t = _OWN.get(k)
    if t and k[0] == 'topic' and k[2] > 1 and not frag: frag = f'p{k[1]}-{k[2]}'       # post N of a forums.funcom.com topic
    if t and k[0] == 'lthread' and k[2] > 1 and not frag:     # the archive's page N of a beta thread (20 posts a page, ours
        order = _ORDER.get(_base(t), [])                      # 100): its first post, or the page it's on when it has no
        if (k[2] - 1) * 20 >= len(order): return None         # id (code review of #43)
        page, anchor = order[(k[2] - 1) * 20]
        if not anchor: return '../' * up + page
        t, frag = page, anchor
    if t and k[0] == 'thread' and k[2] > 1 and not frag:      # the original's page N: the first post we saved from it
        saved = _PAGEOF.get(_base(t), [])
        if saved:
            first = next((p for p, g in saved if g == k[2]), None)
            if not first: return None                         # that page wasn't saved: keep the outside link
            frag = 'p' + first
    if t:
        m = re.match(r'(?:post|p)([\d-]+)$', frag)
        pid = m and m.group(1)
        if pid and f'p{pid}' not in _IDS.get(t, ()):          # the post is on another page of the same thread
            t2 = _POSTS.get((_ns(t[2:]), pid)); t = t2 if t2 and _base(t2) == _base(t) else t
        if pid and f'p{pid}' not in _IDS.get(t, ()): _dropped.append(u)      # a post our copy doesn't have
        frag = f'p{pid}' if pid and f'p{pid}' in _IDS.get(t, ()) else ''
        return '../' * up + t + ('#' + frag if frag else '')
    if k[0] == 'thread':                                       # the 2001-03 forum archive, our own too
        name = f'{k[1]}.html' if k[2] == 1 else f'{k[1]}-{k[2]}.html'
        if os.path.exists(os.path.join(_FORUMS, name)):
            m = re.match(r'post(\d+)$', frag)
            return 'https://anarchaeology.github.io/forums/thread/' + name + (f'#post{m.group(1)}' if m else '')
    return None
_outside, _dropped, _swapped = [], [], 0

# each event's published note (event_sources.tsv, described with the events page below), read before the rows, which
# link it: an event with none would have a row that opens an empty note, so the build stops (code review of #15)
EV_SRC = {r['marker']: r['sources'] for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'event_sources.tsv'),
                                                                    encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
_nonote = [e['marker'] for e in events if not EV_SRC.get(e['marker'], '').strip()]
if _nonote: sys.exit('build_site.py: events with no note in event_sources.tsv (their rows would open an empty note): ' + '; '.join(_nonote))
# a note names its event's sources (owner, 6 Dec 2026): its link (events.tsv) and the threads placed on it
# (event_threads.tsv: the Timeline forum's bar leads to the note), as our copies; told at the end of the build when not
def _place(t):
    """what a link names, for comparing: a version's page (its line aside), or our copy of a page (a thread's page 2 is the
    thread)"""
    t = html.unescape(t.split()[0] if t.startswith('v/') else t)
    if t.startswith('v/'): return t.split('#')[0].removesuffix('.html')
    return re.sub(r'-\d+\.html$', '.html', (_own(t, 0) or t).split('#')[0])
def _named(e): return {_place(t) for t in re.findall(r'\]\(([^)\s]+)\)', EV_SRC[e['marker']])}
_unnamed = []
for e in events:
    _n = _named(e)
    _l = (e.get('link') or '').strip()
    if _l and _place(_l) not in _n: _unnamed.append((e['marker'], 'its link', _l))
    _ls = EVENT_LINKS.get(e['marker'], [])
    if not (_ls and all(x[3] in PROF for x in _ls)):          # (a list by profession is shown under the note)
        for x in _ls:
            if _place(x[1]) not in _n: _unnamed.append((e['marker'], 'a thread placed on it', x[1]))
def event_row(e):
    """an event's row: its version, date and title, and the icon that opens its note on the events page, the page icon a
    version's row has (owner, 6 Dec 2026: an event's row went to one of its sources, a thread, a site, a saved page or a
    line of notes, and not always one its note named, nor the place a version page's list of events goes; the note now
    names every source, and every way to an event goes to its note). A click on the row opens that note in place, under
    it, as a version's notes open (owner, 6 Dec 2026: a new reader clicked an event, nothing opened, and took it that no
    row did): the title is the button, stretched over the row (site.css); the version's number and the icons sit above it."""
    when, title = f'<span class="when">{esc(event_date(e, column=True))}</span>', esc(e['marker'])
    # in the number column, the version it came with (owner, 1 Dec 2026: so a list of events alone still says which
    # patch), linking that version's page; empty for events no one patch brought
    pg = e['page'].strip()
    when = (f'<a class="num" href="v/{esc(pg)}.html" title="Open {esc(pg)}\'s own page">{esc(pg)}</a>' if pg
            else '<span class="num"></span>') + when
    kind = ' staff' if e.get('kind') == 'staff' else ''       # Funcom's people and owners (owner, 2 Dec 2026: staff, not players or tools; Tencent, 3 Dec): their own colour and a round marker
    # an id from its name, so a page can link to it on the timeline: index.html#ev-rubi-ka-2-opens-a-second-copy-of-the-world-for-new-characters
    li = f'<li class="event{kind}" id="ev-{ev_slug(e["marker"])}" data-year="{e["date"][:4]}"><span class="dot"></span>'
    rl = row_link('ev-' + ev_slug(e['marker']), 'this event: ' + esc(e['marker']))
    return li + (f'<div class="row">{when}<button class="title" aria-expanded="false">{CHEV}{title}</button>{rl}'
                 f'<a class="popout" href="events.html#{ev_slug(e["marker"])}" title="Open the event\'s note on the events page" '
                 f'aria-label="Open the event\'s note on the events page: {title}">{PAGE_ICON}</a></div><div class="open" hidden></div></li>')
def prof_list(e):
    """an event's threads by profession (the 18.7 rebalance), every profession listed, the ones with no thread too
    (owner, 2 Dec 2026): in the event's note on the events page since 6 Dec 2026, no longer a list on its timeline row"""
    ls = [[x[0], _own(x[1], 0) or x[1], x[2], x[3]] for x in EVENT_LINKS.get(e['marker'], [])]
    if not (ls and all(x[3] in PROF for x in ls)): return ''
    item = lambda x: (f'<li><span class="why">{esc(x[3])}:</span> <a href="{esc(x[1])}">{esc(x[0])}</a> '
                      f'<span class="why">· {x[2]} post{"" if str(x[2]) == "1" else "s"}</span></li>')
    rows_ = [r_ for _, r_ in sorted([(x[3], item(x)) for x in ls] + [(p_, f'<li class="none"><span class="why">{p_}: not found</span></li>')
                                     for p_ in PROF if p_ not in {x[3] for x in ls}], key=lambda t: t[0])]
    return f'<p>{esc(PROF_LEAD)}</p><ul class="ev-links">{"".join(rows_)}</ul>'
def prof_plain(e):
    """prof_list in words, for events.csv: " Each profession's ...: Adventurer: title (address); ...; Enforcer: not found." """
    ls = {x[3]: x for x in EVENT_LINKS.get(e['marker'], [])}
    if not (ls and all(p_ in PROF for p_ in ls)): return ''
    def one(p_):
        x = ls.get(p_)
        if not x: return f'{p_}: not found'
        u = _own(x[1], 0) or x[1]
        return f'{p_}: {x[0]} ({u if u.startswith("http") else "https://anarchaeology.github.io/timeline/" + u})'
    return ' ' + PROF_LEAD + ' ' + '; '.join(one(p_) for p_ in sorted(PROF)) + '.'
rows, year = [], None
# events before the first version (the website and the beta, 1999-2001: no "after"), at the top under their own years
for e in EV_AFTER.get('', []):
    if e['date'][:4] != year:
        year = e['date'][:4]; rows.append(f'<li class="year" data-year="{year}"><h2 id="y{year}">{year}</h2></li>')
    rows.append(event_row(e))
for v in shown:
    j = P.J[v]
    y = YEAR[v] or year or ''
    if y != year and y:
        rows.append(f'<li class="year" data-year="{y}"><h2 id="y{y}">{y}</h2></li>'); year = y
    has = 'notes' if any(not n['filed'].startswith('dated update') for n in j['notes']) else ('page' if v in P.PAGE else 'line')
    if v in P.PAGE:
        # the row and its icons in one bar, pinned under the search while the patch's notes scroll by (owner, 6 Dec 2026)
        rows.append(f'<li class="v" data-v="{esc(v)}" data-year="{y}" data-has="{has}"><div class="head">'
                    f'<button class="row" aria-expanded="false">{CHEV}<span class="num">{esc(v)}</span><span class="when">{esc(date_short(v))}</span>'
                    + (f'<span class="snip">{esc(snippet(v))}</span>' if has == 'notes' else
                       f'<span class="snip"><span class="badge">{BADGE["page"]}</span> {esc(snippet(v))}</span>') + '</button>'
                    # beside the row's button, not in it: the button opens and closes the notes
                    + row_link(v, esc(v)) +
                    f'<a class="popout" href="v/{esc(v)}.html" title="Open {esc(v)}\'s own page" aria-label="Open {esc(v)}\'s own page">{PAGE_ICON}</a></div>'
                    f'<div class="open" hidden></div></li>')
    else:
        rows.append(f'<li class="v line" data-v="{esc(v)}" data-year="{y}" data-has="line">'
                    f'<div class="row"><span class="num">{esc(v)}</span><span class="when">{esc(date_short(v)) if dated_line(v) else ""}</span>'
                    # (only a version's own page gets "v/": an outside link stays as it is; code review, 1 Dec 2026)
                    f'<span class="snip"><span class="badge">{BADGE["line"]}</span> {re.sub(r"href=\"(?![a-zA-Z][a-zA-Z0-9+.-]*:|/|#)", "href=\"v/", P.line_html(P.LINES[v]["text"]))}</span></div></li>')
    for e in EV_AFTER.get(v, []):
        if e['date'][:4] > year:        # an event in a later year than its version opens that year (2026, after 2023's last patch)
            year = e['date'][:4]; rows.append(f'<li class="year" data-year="{year}"><h2 id="y{year}">{year}</h2></li>')
        rows.append(event_row(e))
# The timeline must be a line (owner, 1 Dec 2026, after the content audit found 13.2.1-13.2.4 dated 2007 among 2001's
# rows): version numbers rise row by row, and no row is dated before a row above it. The build stops on a break,
# naming it. ORDER_OK: the known exceptions, each with its reason.
ORDER_OK = {}
def _vk(v): return [int(x) for x in v.split('.')]
_seq = [('event', e['marker'], e['date'], None) for e in EV_AFTER.get('', [])]
for v in shown:
    _seq.append(('version', v, P.J[v]['date'] if v in P.PAGE or dated_line(v) else '', v))     # (13.3, never released, shows none)
    _seq += [('event', e['marker'], e['date'], None) for e in EV_AFTER.get(v, [])]
_breaks, _latest, _prev_v = [], ('', ''), None
for kind, name, d, v in _seq:
    if v:
        if _prev_v and _vk(v) <= _vk(_prev_v): _breaks.append(f'version {v} comes after {_prev_v}')
        _prev_v = v
    if not d: continue
    if d < _latest[0] and name not in ORDER_OK:
        _breaks.append(f'{kind} {name} ({d}) is dated before {_latest[1]} ({_latest[0]}), above it')
    if d > _latest[0]: _latest = (d, name)
if _breaks: sys.exit('The timeline is out of order:\n  ' + '\n  '.join(_breaks))
# Eras: each begins at its launch event and runs to the next, in the timeline's own order (owner, 1 Dec 2026: an era
# filter beside the year). Every version and event gets its era; year headings show when anything under them does.
ERAS = [('beta', 'Beta', None), ('launch', 'Launch', 'AO launches in North America and the Nordic countries'),
        ('nw', 'Notum Wars', 'Notum Wars launches'), ('sl', 'Shadowlands', 'Shadowlands launches'),
        ('ai', 'Alien Invasion', 'Alien Invasion launches'), ('le', 'Lost Eden', 'Lost Eden launches, introducing battlestations and research levels'),
        ('lox', 'Legacy of the Xan', 'Legacy of the Xan launches'),
        ('rebalance', 'Post-rebalance', 'The profession rebalance goes live with 18.7')]     # owner, 1 Dec 2026: LoX's breakpoint
for _k, _n, _m in ERAS[1:]:
    if not any(e['marker'] == _m for e in events): sys.exit('era starts at an unknown event: ' + _m)
era, era_years, _era_of = ERAS[0][0], {}, []
_edate = {e['marker']: e['date'] for e in events}
_found = set()
for i, r in enumerate(rows):
    for _k, _n, _m in ERAS[1:]:
        # the launch event's row, by its id (not its title's markup, which changed once and left every row in the
        # Beta era: code review of #18)
        if r.startswith('<li class="event') and f' id="ev-{ev_slug(_m)}"' in r:
            era = _k; _found.add(_k)
            # the launch day's own patch sits just before its event: it opens the new era too
            j = i - 1
            while j >= 0 and (_v := re.search(r'data-v="([^"]+)"', rows[j])) and P.J[html.unescape(_v.group(1))]['date'] == _edate[_m]:
                _era_of[j] = era; j -= 1
    _era_of.append(None if r.startswith('<li class="year"') else era)
if len(_found) != len(ERAS) - 1:
    sys.exit('build_site.py: no timeline row starts the era(s) ' + ', '.join(k for k, _, _ in ERAS[1:] if k not in _found))
for i, r in enumerate(rows):
    if _era_of[i] is None: continue
    rows[i] = re.sub(r'^<li ', f'<li data-era="{_era_of[i]}" ', r, count=1)
    _y = re.search(r'data-year="(\d{4})"', r)
    if _y: era_years.setdefault(_era_of[i], []).append(_y.group(1))
# the eras as a section of the Filter panel (owner, 6 Dec 2026: no Era dropdown of its own beside it), several at once;
# none chosen is all of them
era_opts = ''.join(f'<label class="tag"><input type="checkbox" name="era" value="{k}"> {esc(n)} ({min(era_years[k])}–{"" if k == ERAS[-1][0] else max(era_years[k])})</label>'
                   for k, n, _ in ERAS if k in era_years)

# --- the tags (owner, 1 Dec 2026: filter tags per note line, prepared by reading every line; tags_merge.py) ---
# data/tags.json: {"lines": {version: {"set/line": [tag, ...]}}}, fetched the first time a tag is picked. Lines tagged
# "unsure" are left out until reviewed; "sure" and "likely" count. The picker groups the tags by family; "any" shows
# versions with a line carrying any picked tag, "all" those with one line carrying every picked tag (Engineer + Pets).
TAG_GROUPS = [('Professions', 'professions.tsv', 'professions'), ('Breeds', 'breeds.tsv', 'breeds'), ('Side', 'side.tsv', 'sides')]
TOPICS = [('weapons', 'Weapons'), ('specials', 'Weapon specials'), ('armor', 'Armor'), ('utilities', 'Utilities'),
          ('implants', 'Implants & symbiants'), ('perks', 'Perks'), ('pets', 'Pets'), ('bosses', 'Bosses'), ('pvp', 'PvP'),
          ('tradeskills', 'Tradeskills'), ('research', 'Research'), ('mechanics', 'Game mechanics'), ('missions', 'Missions')]
_slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
TAGS = collections.defaultdict(dict)          # version -> line -> set of tag keys
LABEL, GROUP = {}, collections.OrderedDict()
def _tag_rows(f):
    p = os.path.join(harvest, 'tags', f)
    return [r for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t') if r['confidence'] != 'unsure'] if os.path.exists(p) else []
for g, f, col in TAG_GROUPS:
    GROUP[g] = []
    for r in _tag_rows(f):
        for x in [x.strip() for x in r[col].split(';') if x.strip()]:
            k = _slug(x); LABEL[k] = x
            if k not in GROUP[g]: GROUP[g].append(k)
            v, sl = r['id'].split('/', 1); TAGS[v].setdefault(sl, set()).add(k)
GROUP['Professions'].sort(); GROUP['Breeds'].sort(); GROUP['Side'].sort(key=['omni', 'clan', 'neutral'].index)
GROUP['Topics'] = []
for fam, lab in TOPICS:
    k = _slug(lab); LABEL[k] = lab; GROUP['Topics'].append(k)
    for r in _tag_rows(f'{fam}.tsv'):
        v, sl = r['id'].split('/', 1); TAGS[v].setdefault(sl, set()).add(k)
GROUP['Topics'].sort(key=lambda k: LABEL[k].lower())      # in the Filter panel by name (owner, 7 Dec 2026), after the three switches below
_shown_set = set(shown)
# each tag's number in the Filter panel: counted below from the lines the pages show (shown_tags), the ones the filter
# itself goes by (data/tags.json)
TAG_VERSIONS = collections.Counter()
# Events, first among the topics (owner, 1 Dec 2026: "a way to browse only the events"), in the events' amber: not a
# tag on lines but a switch for the event rows (site.js); its number is how many events there are
LABEL['events'] = 'Events'; GROUP['Topics'].insert(0, 'events'); TAG_VERSIONS['events'] = len(events)
# "Patches" beside it (owner, 2 Dec 2026): the same switch for the versions; its number is how many versions there are
LABEL['patches'] = 'Patches'; GROUP['Topics'].insert(1, 'patches'); TAG_VERSIONS['patches'] = len(shown)
# "No notes" after them (owner, 5 Dec 2026): the same switch for the versions whose notes haven't been found (a row
# with data-has="page"); its number is how many there are
LABEL['nonotes'] = 'No notes'; GROUP['Topics'].insert(2, 'nonotes')
TAG_VERSIONS['nonotes'] = sum(1 for v in shown if v in P.PAGE and not own_notes(v))
# a line's tags go on the element showing it (plain_pages.tidy): a line joined into the one before adds its tags to
# that row ("data-also"), and each part of a line shown as several items carries the line's tags ("1/29.2")
# Tags a shown part doesn't hold the words for (code review, 3 Dec 2026): 11.1's line 1/27 starts with the end of
# 1/26's sentence ("submachine gun the fixers get"), shown joined to 1/26, which has Fixer and Weapons itself; of
# 14.6's line 1/29, only the fourth part names Special Arrows.
# (and only its second, bows going by Physical Initiative, is about Martial Artists and Meta-Physicists: the owner's tag
# check, 7 Dec 2026)
_MA_MP = {'martial-artist', 'meta-physicist'}
NOT_ON_PART = {('11.1', '1/27'): {'fixer', 'weapons'}, ('14.6', '1/29'): {'weapon-specials'} | _MA_MP,
               ('14.6', '1/29.2'): {'weapon-specials'}, ('14.6', '1/29.3'): {'weapon-specials'} | _MA_MP,
               ('14.6', '1/29.4'): _MA_MP}
def shown_tags(v):
    have, out = TAGS[v], {}
    heads = {r['id'] for C in P.CLEAN.get(v, {}).values() for r in C['rows'] if r['kind'] == 'h'}
    split = {h for h in heads if any(r['id'].startswith(h + '.') for C in P.CLEAN.get(v, {}).values() for r in C['rows'])}
    for el, also in re.findall(r'data-l="([^"]+)"(?: data-also="([^"]+)")?', notes_html(v)):
        ts = set(have.get(el.split('.')[0], ())).union(*(have.get(a, ()) for a in also.split())) - NOT_ON_PART.get((v, el), set())
        if el in split: ts = set()          # (code review of #12)
        if ts: out[el] = ts
    shown_ids = {k.split('.')[0] for k in out}
    for sl, ts in have.items():          # a line on no element of its own (a preamble the timeline hides) keeps its tags
        if sl not in shown_ids and sl not in P.DROPPED.get(v, ()): out.setdefault(sl, ts)     # (not one dropped as a repeat)
    return out
SHOWN_TAGS = {v: shown_tags(v) for v in TAGS if v in _shown_set}
# no tag on a line the page leaves out (a repeat of another version's notes): tags_merge.py gives them none; one here
# means the tag files are older than the cleaned notes (owner, 6 Dec 2026)
_tag_left_out = sorted(f'{v}/{sl}' for v in TAGS for sl in TAGS[v] if sl in P.DROPPED.get(v, ()))
if _tag_left_out:
    sys.exit(f'build_site.py: {len(_tag_left_out)} tagged line(s) the pages leave out, e.g. {", ".join(_tag_left_out[:5])}: '
             'run python -I tools/tags_merge.py harvest')
json.dump({'lines': {v: {sl: sorted(ks) for sl, ks in t.items()} for v, t in SHOWN_TAGS.items()}},
          open(os.path.join(out, 'data', 'tags.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# A tag's number is how many lines carry it: the lines an opened patch shows, the ones the stepper steps through and the
# count line counts (plans/reading.md, phase 3: one unit everywhere, owner, 6 Dec 2026; it counted patches before). A
# line joined into another (data-also) keeps a key of its own in tags.json but has no row of its own: its tags are
# counted on the line it joined, once. (data/notes.json's build check below holds the two to the same lines.)
_JOINED = {v: {a for x in re.findall(r'\sdata-also="([^"]+)"', notes_html(v)) for a in x.split()} for v in SHOWN_TAGS}
TAG_VERSIONS.update(k for v, t in SHOWN_TAGS.items() for sl, ks in t.items() if sl not in _JOINED[v] for k in ks)

# --- every line of the notes as one table: data/patch-notes.csv, for anyone (or anyone's AI) working through the history
# without the pages (owner, 5 Dec 2026). One row per line as the version pages show it (plain_pages.tidy: a sentence
# the source broke over two lines is one row, items run together on one line are rows of their own, "1/29.2"), with
# the id of its link ("1/23": set 1, line 23) and the page's own tags for it. A short bold line is a heading: not a row,
# but the "section" of the lines under it; a bold sentence is a row like any other (code review of #11). "source" is the
# copy the text was taken from. The part of Funcom's list that only repeats another version's notes (17.5.1, 18.3.1) is
# left out, as on the page.
_HEAD = re.compile(r'\*\*([^*]+?)\*\*:?|\*([A-Za-z][^*]{0,58}[^*.!?])\*:?')     # (as plain_pages.text_html reads them)
def _heading(words):
    w = words.strip()
    if w.count('**') == 1 and (w.startswith('**') or w.endswith('**')): w = f"**{w.strip('*')}**"    # a bold left open (11.3, 18.8.16)
    m = _HEAD.fullmatch(w)
    if not m: return None
    h = (m.group(1) or m.group(2)).strip().rstrip(':').strip()
    # short, and not a sentence: a full stop only on a short one ("RPG, Balance etc."), as the pages show them
    return h if len(h) <= 70 and not re.search(r'[!?]$', h) and not (h.endswith('.') and len(h) > 40) else None
def _plain(words):
    t = md_plain(words)
    while (m := P.MARK.match(t)): t = t[m.end():].lstrip()       # a mark inside the bold ("**- Mouse turn added!**")
    return t.strip()
with open(os.path.join(out, 'data', 'patch-notes.csv'), 'w', encoding='utf-8', newline='') as _fh:
    _w = csv.writer(_fh)
    _w.writerow(['version', 'date', 'date_how', 'part', 'part_date', 'set_heading', 'section', 'line', 'text', 'tags', 'source', 'source_url',
                 'combined', 'url'])
    _rows, _count = 0, collections.Counter()
    for v in shown:
        if v not in P.PAGE: continue
        j = P.J[v]
        _how = P.date_why(v, j['date_from'].split(', ')[-1]) if j['date'] else ''
        _st = SHOWN_TAGS.get(v, {})      # the lines' tags as tags.json and the Filter panel have them (code review of #20)
        for si, n in enumerate(j['notes'], 1):
            _src = n['sources'][0]
            _comb = 'yes' if n.get('combined_from') else ''      # made by hand from several copies (inventory/combined_notes.json)
            _later = n['filed'].startswith('dated update')
            _rep = P.REPEATS.get(v) if si == 1 and not _later else None
            _from = (P.lead_lines(n['text'], v, n['date']) + _rep[0]) if _rep else None     # where the repeat starts
            _sec = ''
            C = P.CLEAN.get(v, {}).get(si)
            if C:      # the cleaned notes: each line's kind is written down, nothing to work out
                for r in C['rows']:
                    if r['kind'] == 'x': continue
                    if r['kind'] == 'h': _sec = md_plain(r['text']); continue
                    text = md_plain(r['text'].replace('\\*', '\x00')).replace('\x00', '*')
                    _part = 'later update' if _later else 'notes'
                    _w.writerow([v, j['date'], _how, _part, n['date'] if _later else '', n['heading'], _sec, r['id'], text,
                                 '; '.join(sorted(LABEL.get(k, k) for k in _st.get(r['id'], ()))), P.place(_src)[1], _src.get('url', ''),
                                 _comb, f'https://anarchaeology.github.io/timeline/v/{v}.html#{r["id"]}'])
                    _rows += 1
                    if _part == 'notes': _count[v] += 1
                continue
            for ln, _ind, _item, words, part, also, _took in P.tidy(n['text']):
                if not words.strip(): continue
                h = None if _item else _heading(words)
                if h: _sec = h; continue
                text = _plain(words)
                if not text: continue
                lid = f'{si}/{ln + 1}' + (f'.{part}' if part > 1 else '')
                if _rep and ln >= _from: continue          # the repeat of another version's notes: not shown, not a row
                _part = 'later update' if _later else 'notes'
                _w.writerow([v, j['date'], _how, _part, n['date'] if _later else '', n['heading'], _sec, lid, text,
                             '; '.join(sorted(LABEL.get(k, k) for k in _st.get(lid, ()))), P.place(_src)[1], _src.get('url', ''),
                             _comb, f'https://anarchaeology.github.io/timeline/v/{v}.html#{lid}'])
                _rows += 1
                if _part == 'notes': _count[v] += 1
print('patch-notes.csv:', _rows, 'lines')
# (named notes.csv until 6 Dec 2026: the site says "patch notes", owner. The old name gone from an output folder built
# before the rename, so it can't be published stale)
if os.path.exists(os.path.join(out, 'data', 'notes.csv')): os.remove(os.path.join(out, 'data', 'notes.csv'))
# --- every patch number in one table: data/patches.csv (code review of #11: "list every patch and its date" can't
# be answered from patch-notes.csv, which has no rows for versions without notes). The timeline's patches, then the numbers
# that have no row: test builds, and numbers never live, with the version whose page covers them. (versions.csv until
# 6 Dec 2026: the site says "patch notes", so the table is named for patches; owner)
with open(os.path.join(out, 'data', 'patches.csv'), 'w', encoding='utf-8', newline='') as _fh:
    _w = csv.writer(_fh)
    _w.writerow(['version', 'status', 'date', 'date_how', 'notes', 'note_lines', 'combined', 'see', 'line', 'url'])
    _n = collections.Counter()
    for v in P.order:
        r = P.LINES.get(v, {}); show = r.get('show', '')
        j = P.J[v]
        if v in ALL:
            status = 'live'
            how = P.date_why(v, j['date_from'].split(', ')[-1]) if j['date'] else ''
            comb = 'yes' if any(n.get('combined_from') for n in j['notes']) else ''
            _w.writerow([v, status, j['date'], how, 'yes' if own_notes(v) else 'no', _count[v], comb, '',
                         md_plain(r.get('text', '')) if not own_notes(v) else '', f'https://anarchaeology.github.io/timeline/v/{v}.html'])
        elif show.startswith(('under:', 'on:')):
            status = 'test build' if show.startswith('under:') else 'never live'
            see = show.split(':', 1)[1]
            text = md_plain(r.get('text', '') or P.LINES.get(next((x for x, y in P.LINES.items() if y.get('show') == show and y.get('text')), ''), {}).get('text', ''))
            _w.writerow([v, status, '', '', 'no', 0, '', see, text, f'https://anarchaeology.github.io/timeline/v/{see}.html'])
        else: continue
        _n[status] += 1
print('patches.csv:', dict(_n))
# (the table's old name gone from an output folder built before the rename, so it can't be published stale: code
# review of #21)
if os.path.exists(os.path.join(out, 'data', 'versions.csv')): os.remove(os.path.join(out, 'data', 'versions.csv'))
tag_picker = ('<details class="tagpick" id="tagpick"><summary>Filter <span id="tagn" class="tagn"></span></summary><div class="tagpanel">'
              f'<fieldset class="eras"><legend>Era</legend>{era_opts}</fieldset>'
              # what is matched said where it is chosen: a line, and the tags it has (owner, 6 Dec 2026; the grey note under
              # the chips is gone)
              '<p class="mode" role="radiogroup" aria-labelledby="modelead"><span class="lead" id="modelead">Show a line if it has:</span>'
              '<label><input type="radio" name="tagmode" value="any" checked> any of the chosen tags</label>'
              '<label><input type="radio" name="tagmode" value="all"> all of the chosen tags</label></p>'
              + ''.join(f'<fieldset><legend>{esc(g)}</legend>' + ''.join(
                  f'<label class="tag{" ev" if k == "events" else ""}"><input type="checkbox" value="{k}" data-label="{esc(LABEL[k])}"> {esc(LABEL[k])} <span class="n">{TAG_VERSIONS[k]}</span></label>'
                  for k in ks if TAG_VERSIONS[k]) + '</fieldset>' for g, ks in GROUP.items())
              # each number in its own unit, unexplained: readers work it out from context (owner, 6 Dec 2026)
              + '<p class="tagfoot"><button type="button" id="tagclear">Clear</button></p></div></details>')
# (llms.txt named in the page's head too, for an agent reading the timeline's code rather than its footer: code
# review of #26; it isn't shown)
index = (head('Timeline - Anarchaeology', 0, '<link rel="alternate" type="text/plain" href="llms.txt" title="For AI agents: where the data is">') + '<body class="landing">'
         # the title back (owner, 1 Dec 2026), its one sentence under it
         '<header class="top"><div class="wrap masthead">' + masthead('Timeline', f'<p class="lede">{esc(P.INDEX_INTRO)}</p>') + '</div></header>'
         '<main class="wrap"><section class="controls" aria-label="Search and filters">'
         # the search box and Filter on one line, Filter at its right (owner, 6 Dec 2026); no Year filter (4 Dec 2026)
         # the way back to the front page for a reader far down the timeline: the logo, shown in this pinned row once
         # the masthead and its own link have scrolled out of sight (owner, 11 Dec 2026; site.css, site.js). The logo
         # alone, no words beside it (owner's choice on the Strategy Guide, where it came first)
         '<div class="qrow"><a class="home" href="/" aria-label="Anarchaeology, the front page" title="Anarchaeology, the front page">'
         '<img src="/logo.png" alt="" width="30" height="30"></a>'
         '<div class="qbox"><input id="q" type="search" placeholder="Search" autocomplete="off" aria-label="Search the notes">'
         f'<button type="button" id="qclear">Clear</button></div>{tag_picker}'
         '</div><div id="chips" class="chips" hidden></div>'
         # the count, and beside it the steps through every matching line on the timeline (plans/reading.md, phase 3:
         # one place for the whole timeline, not a bar in each opened patch; owner, 6 Dec 2026)
         '<div class="countrow"><p id="count" class="count" aria-live="polite"></p>'
         # each with its key shown on it, j and k, as Gmail and GitHub step (owner, 6 Dec 2026: a hint isn't seen; the
         # letter on the button is); not on a screen without a keyboard (site.css). The next one first: the first thing
         # a reader does is go down, and the keys read j, k (owner, 6 Dec 2026)
         '<span id="fnav" class="fnav" hidden><button type="button" class="fstep" data-d="1" aria-label="Next matching line" aria-keyshortcuts="j">'
         '<span aria-hidden="true">↓</span><kbd aria-hidden="true">j</kbd></button>'
         '<button type="button" class="fstep" data-d="-1" aria-label="Previous matching line" aria-keyshortcuts="k">'
         '<span aria-hidden="true">↑</span><kbd aria-hidden="true">k</kbd></button>'
         '<label><input type="checkbox" id="fonly"> Matching lines only</label></span></div></section>'
         f'<ol class="timeline" id="timeline">{"".join(rows)}</ol></main>'
         + foot() +      # (the two pages on where it all comes from: owner, 1 Dec 2026, unobtrusive; the forum: 2 Dec)
         f'<script src="{ASSET["site.js"]}" defer></script></body></html>')
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write(index)

# --- how the notes were found (the same text as the plain page) ---
src = ''.join(f'<{"h2" if t == "h2" else "p"}>' + re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', esc(x)) + f'</{"h2" if t == "h2" else "p"}>'
              for t, x in P.SOURCES[1:])
open(os.path.join(out, 'sources.html'), 'w', encoding='utf-8', newline='\n').write(
    head('Sources - Timeline - Anarchaeology', 0) + '<body class="prose">'
    + text_top('Sources', 'How these patch notes were found.') +
    f'<main class="wrap text">{src}</main></body></html>')

# --- every patch number on one page (owner, 8 Dec 2026: for a reader who knows the patch they want and looks it up by its
# number; dense, just the numbers; only patches with notes, their own or later updates (15.0.4, 18.8.35), owner, 8 Dec
# 2026): a block for each major
# number, a line for each series (14.4: 14.4.2, 14.4.3), each number linked to its page with its date as the tooltip; no
# search box (owner, 8 Dec 2026). Linked from the timeline's foot ---
# sorted by number, not taken in ALL's order (summary.tsv's), so a row out of place there can't misplace one here (code
# review of #44)
_with_notes = sorted((v for v in ALL if P.J[v]['notes']), key=_vk)
_majors = {}
for v in _with_notes: _majors.setdefault(v.split('.')[0], {}).setdefault('.'.join(v.split('.')[:2]), []).append(v)
_blocks = ''.join(
    # the series lines in one box beside the major number (code review of #44: not the heading spanning a set count of rows)
    f'<section class="major"><h2>{esc(m)}</h2><div class="lines">' + ''.join(
        '<p class="series">' + ''.join(
            f'<a href="v/{esc(v)}.html" title="{esc(date_short(v))}">{esc(v)}</a>'
            for v in vs) + '</p>' for vs in ss.values()) + '</div></section>'
    for m, ss in _majors.items())
open(os.path.join(out, 'patches.html'), 'w', encoding='utf-8', newline='\n').write(
    head('All patches - Timeline - Anarchaeology', 0) + '<body class="prose patches">'
    + text_top('All patches', f'Every patch with notes: {len(_with_notes)} of the {len(ALL)}.') +
    '<main class="wrap">'
    f'<div class="pgrid">{_blocks}</div></main>'
    '</body></html>')

# --- where the events come from (owner, 1 Dec 2026): every event, in date order, with how it is known and dated;
# HARVEST/inventory/event_sources.tsv, one entry per event in plain words, with [label](target) links: a web address, a
# version's page ("v/12.9"; at the line the entry quotes, when it quotes one), or a page hosted here ("t/...") ---
# (EV_SRC, the entries, is read before the timeline's rows, which link them)
def quoted_line(v, text):
    """The line of v's notes an entry quotes: the first line that one of its quotations names alone ("a ... b" in parts),
    as the timeline's own link does (code review of #6: 17.4's note went to the longest quoted line, the timeline to the first)."""
    hits = [h for q in re.findall(r'"([^"]+)"', text) for part in q.split('...') if len(norm(part)) > 8
            for h in [line_hits(v, part)] if len({t for _, t in h}) == 1]        # the same line in two sets: the first
    return hits[0][0][0] if hits else ''
def ev_link(e):
    """A note's links; one to the version the event's own link opens goes to the same line (code review of #6)."""
    own = e.get('link') or ''
    def f(m):
        label, target = m.group(1), html.unescape(m.group(2))
        if target.startswith('v/'):
            target = target.removesuffix('.html')
            at = own.split('#', 1)[1] if own.startswith(target + '.html#') else quoted_line(target[2:], html.unescape(m.string))
            target += '.html' + (f'#{at}' if at else '')
        return f'<a href="{esc(target)}">{label}</a>'
    return f
ev_html = ''.join(
    f'<section class="ev-src" id="{ev_slug(e["marker"])}"><h2><span class="when">{esc(event_date(e))}'
    # back to the version page that lists it, the one live at the time (owner, 5 Dec 2026)
    + (f' · <a href="v/{esc(EV_VER[e["marker"]])}.html">{esc(EV_VER[e["marker"]])}</a>' if e['marker'] in EV_VER else '')
    # a link to this note, right of the date and version, the same place on every note however its title wraps (owner,
    # 6 Dec 2026); a click copies it (version.js), as a timeline row's link icon does. Its event's share page, which
    # "#note" sends on to this note, here, and gives a chat app the event's card (owner, 8 Dec 2026; SHARE below)
    + f' <a class="notelink" href="s/ev-{ev_slug(e["marker"])}.html#note" title="Copy a link to this note" '
      f'aria-label="Copy a link to this note">{LINK_ICON}</a>'     # (short: it is read as part of the heading; code review of #19)
    + f'</span>{esc(e["marker"])}</h2>'
    f'<p>{re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", ev_link(e), esc(EV_SRC.get(e["marker"], "")))}</p>{prof_list(e)}</section>'
    for e in sorted(events, key=lambda e: e['date']))   # each section's id is its event's own name, as on the timeline, so a
    # shared link keeps its event when others are added (code review of #6: the ids were e1, e2... by place)
open(os.path.join(out, 'events.html'), 'w', encoding='utf-8', newline='\n').write(
    head('Events - Timeline - Anarchaeology', 0) + '<body class="prose">'
    + text_top('Events', 'Every event on the timeline with where it comes from and how its date is known.')
    + '<main class="wrap text">'
    f'{ev_html}</main><script src="{ASSET["version.js"]}" defer></script></body></html>')

# --- share pages: s/<row>.html, one for each row with a link icon (owner, 8 Dec 2026). A chat app (Discord) drops the part
# of a link after "#" before it fetches the page for its card, so every link to a row of the timeline ("./#12.6",
# "./#ev-...") showed the timeline's own card. A share page carries the row's card (the patch's page has the same one)
# and sends a reader on at once to the row: s/12.6.html to ./#12.6, s/12.6.html#1/35 to the line ./#12.6/1/35, and an
# event's s/ev-....html to ./#ev-..., or with "#note" to its note on the events page. By script, not <meta refresh>: a
# chat app runs no script, and one that followed a refresh would read the timeline's card instead. Without script, the
# page shows the card's words and a link on. Not for search engines: the timeline and the patch pages are the pages.
os.makedirs(os.path.join(out, 's'), exist_ok=True)
SHARE = {}
for v in ALL:
    SHARE[v] = (f'Anarchy Online {v} - Timeline - Anarchaeology', f'Patch {v}', v, card_patch(v), f'../#{v}',
                f"'../#{v}'+(h?'/'+h:'')", f'{esc(v)} on the timeline')
for e in events:
    k = 'ev-' + ev_slug(e['marker'])
    SHARE[k] = (f'{e["marker"]} - Timeline - Anarchaeology', e['marker'], e['marker'], card_event(e), f'../#{k}',
                f"h==='note'?'../events.html#{k[3:]}':'../#{k}'", 'This event on the timeline')
for k, (title, card, name, desc, to, js, label) in SHARE.items():
    go = f'<script>(function(){{var h=location.hash.slice(1);location.replace({js})}})()</script>'
    open(os.path.join(out, 's', f'{k}.html'), 'w', encoding='utf-8', newline='\n').write(
        head(title, 1, '<meta name="robots" content="noindex">' + go,
             desc=desc, name=card) + '<body class="prose">'
        + text_top(name, esc(desc), '../') + f'<main class="wrap text"><p><a href="{esc(to)}">{label}</a></p></main></body></html>')
for f in os.listdir(os.path.join(out, 's')):         # a row gone (an event renamed) leaves no page behind
    if f.endswith('.html') and f[:-5] not in SHARE: os.remove(os.path.join(out, 's', f))
print('share pages:', len(SHARE))

# --- the events as one table: data/events.csv, so the events can be read without a clone (code review of #11): each
# one's date as the timeline shows it, its title, the version page that lists it, and its published note in plain text,
# links written out after their words ("press release (https://...)"); the research notes in events.tsv stay out
def _abs(t):
    if not t or t.startswith(('http://', 'https://')): return t
    path, _, frag = t.partition('#')
    if path.startswith(('v/', 't/')) and not path.endswith('.html'): path += '.html'
    return f'https://anarchaeology.github.io/timeline/{path}' + (f'#{frag}' if frag else '')
with open(os.path.join(out, 'data', 'events.csv'), 'w', encoding='utf-8', newline='') as _fh:
    _w = csv.writer(_fh)
    _w.writerow(['date', 'date_shown', 'certainty', 'event', 'version', 'kind', 'note', 'link', 'url'])
    for e in sorted(events, key=lambda e: e['date']):
        note_ = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'{m.group(1)} ({_abs(m.group(2))})', EV_SRC.get(e['marker'], ''))
        note_ += prof_plain(e)            # as the events page shows it, the rebalance's threads by profession too (code review of #15)
        _w.writerow([e['date'], event_date(e), e['certainty'], e['marker'], EV_VER.get(e['marker'], ''), e.get('kind', ''),
                     note_, _abs(e.get('link', '')), f'https://anarchaeology.github.io/timeline/events.html#{ev_slug(e["marker"])}'])
print('events.csv:', len(events), 'events')

# --- llms.txt: where an AI agent reading the timeline should look (plans/reading.md, "Alongside"; owner, 6 Dec 2026).
# Agents mostly fetch pages without running the page's script, and one asked to read the notes would fetch the 357
# patch pages one by one, a burst GitHub Pages' rate limit stops; the tables hold everything, one request each. In the
# llms.txt convention (llmstxt.org): a title, a summary, then lists of links. Public wording: the owner checks it.
# The Timeline forum's thread table, data/forum-threads.csv, is written later by forum_lists.py (owner, 7 Dec 2026)
_mb = os.path.getsize(os.path.join(out, 'data', 'patch-notes.csv')) / 1e6
_T = 'https://anarchaeology.github.io/timeline/'
open(os.path.join(out, 'llms.txt'), 'w', encoding='utf-8', newline='\n').write(f"""# Anarchaeology Timeline

> Anarchy Online's history told through its patch notes and major events: every patch from 2001 on, with its notes, its
> date and how that date is known, the events between patches, and copies of the forum threads and Funcom articles they
> link.

To read the notes, use the tables below, one request each, rather than the {len(shown)} patch pages: the site is hosted on
GitHub Pages, which limits how many pages one visitor can fetch in a short time. The tables are UTF-8 CSV with quoted
fields; read them with a CSV parser.

## Data

- [All patch notes]({_T}data/patch-notes.csv): every line of every patch's notes, one row each, with its date, tags and source (CSV, {_mb:.1f} MB)
- [Every patch]({_T}data/patches.csv): every patch number, its date and how that date is known, test builds and numbers never live included (CSV)
- [Every event]({_T}data/events.csv): every event on the timeline, with its note and sources (CSV)
- [Every copy of the notes]({_T}copies.csv): each copy of the notes that was found, with its date and link (CSV)
- [Every Timeline forum thread]({_T}data/forum-threads.csv): every forum thread and Funcom article in the Timeline forum, one row each, with who started it and when, its number of posts and how many were saved, the patches and events that link it, and the copy it was rebuilt from (CSV)

## Timeline forum

The forum threads and Funcom articles the timeline links, copied onto this site: forum threads from 2001 to 2023,
and Funcom's letters, news and press releases from 1999 to 2014. To find threads, read the thread table above, one
request, and filter it by title, date, patch or event; then fetch only the threads you need, rather than paging through
the forum's lists. Thread pages are plain HTML: `t/<thread>.html`, then `t/<thread>-2.html` and so on (the table's
`pages` column says how many; an `Ol` page is the 2001 beta forum's, numbered on its own: the archive's `l` page). Threads from 2001-03 are also in the forum archive
(https://anarchaeology.github.io/forums/llms.txt), with the rest of those years' forum; the archive ends with 2003, so
later threads are only here.

- [The Timeline forum]({_T}forum/index.html): its two boards, patch and event threads, and Funcom's letters and articles

## Optional

- [How the notes were found]({_T}sources.html)
- [A guide to the data, and the source code](https://raw.githubusercontent.com/Anarchaeology/timeline/main/AGENTS.md)
""")

# the list of every copy, which sources.html links (plain_pages.py writes it to HARVEST/plain)
import shutil
shutil.copyfile(os.path.join(harvest, 'plain', 'copies.csv'), os.path.join(out, 'copies.csv'))
# the page for an address that isn't there. GitHub Pages serves it at whatever address was asked for, so its links are
# absolute: the section lives at /timeline/
open(os.path.join(out, '404.html'), 'w', encoding='utf-8', newline='\n').write(
    head('Page not found - Timeline - Anarchaeology', 0).replace('href="site.css', 'href="/timeline/site.css')
    + '<body class="prose">' + text_top('Page not found', 'There is no page at this address. <a href="/timeline/">Back to the Timeline</a>', '/timeline/')
    + '</body></html>')
# every line the notes show joined into the one before, or split into several items (plain_pages.tidy), for review:
# a new or re-extracted note that trips the rules shows up here as a change (code review, 3 Dec 2026)
with open(os.path.join(harvest, 'inventory', 'tidied.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('version\tline\thow\twords as shown\n')
    for v in ALL:
        for (w, lid), (how, words) in P.TIDIED.items():
            if w == v: f.write(f'{v}\t{lid}\t{how}\t{words[:150]}\n')
def _fix(path, up):
    global _swapped
    s = open(path, encoding='utf-8').read()
    def rep(m):
        global _swapped
        u = _html.unescape(m.group(1)); o = _own(u, up)
        if o: _swapped += 1; return 'href="' + esc(o) + '"'
        if _key(u)[0] in ('thread', 'post', 'topic', 'lthread') and 'anarchaeology.github.io/' not in u:     # (our forum archive is ours)
            _outside.append((os.path.relpath(path, out), u))
        return m.group(0)
    s2 = re.sub(r'href="(https?://[^"]+)"', rep, s)
    if s2 != s: open(path, 'w', encoding='utf-8', newline='\n').write(s2)
for _p in ('index.html', 'events.html'): _fix(os.path.join(out, _p), 0)
for _v in ALL: _fix(os.path.join(out, 'v', f'{_v}.html'), 1)

# --- the notes as one file: data/notes.json (plans/reading.md, phase 2). The timeline opens every version and event
# from it and searches it: one request for all the notes, none per row (owner, 6 Dec 2026: GitHub's rate limit; the
# pages stay, for direct links and readers who want one page). Read back from the finished pages, their links already
# made ours, so a row shows what it showed when it fetched its page:
#   "v": {version: {"h": its notes as an opened row shows them, "l": [[line id, text], ...]}}, every version on the
#        timeline. "h": the page's notes without Funcom's preambles and the Source and Date lines (the page keeps them),
#        addresses made for the timeline, a folder up from the page; only for a row that opens (a page of its own).
#        "l": its text a line at a time, as the search reads it (a line of the notes on a line, a version's line about
#        itself after them), with the id of the note line it is on ("" for a heading, a later update's date, that line).
#   "e": {event id: its note as the events page shows it, without its title}
_TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>')
def _element_end(s, start, what):
    """where the element whose start tag is at `start` ends (the pages are ours: every element closed, text escaped)"""
    name, depth = _TAG.match(s, start).group(2).lower(), 0
    for t in _TAG.finditer(s, start):
        if t.group(2).lower() != name: continue
        depth += -1 if t.group(1) else 1
        if depth == 0: return t.end()
    sys.exit(f'build_site.py: {what}: a <{name}> never closed')
def _without(s, classes, what):
    """s without the elements carrying any of the classes"""
    keep, k = [], 0
    for t in _TAG.finditer(s):
        if t.start() < k or t.group(1): continue
        c = re.search(r'\bclass="([^"]*)"', t.group(3))
        if c and classes & set(c.group(1).split()):
            keep.append(s[k:t.start()]); k = _element_end(s, t.start(), what)
    return ''.join(keep) + s[k:]
def _inner(s, start_tag, what):
    """what is inside the element that opens with start_tag"""
    a = s.find(start_tag)
    if a < 0: sys.exit(f'build_site.py: {what}: no {start_tag}')
    b = _element_end(s, a, what)
    return s[a + len(start_tag):s.rindex('</', a, b)]
def _for_timeline(h, v):
    """a version page's addresses as the timeline needs them: a relative one gets "v/", an in-page "#" one goes to that
    page; anything with a scheme or from the root stays (as site.js did to a fetched page: code review, 1 Dec 2026)"""
    def one(m):
        u = html.unescape(m.group(2))
        if u.startswith('#'): u = f'v/{v}.html{u}'
        elif not re.match(r'(?i)(?:[a-z][a-z0-9+.-]*:|/)', u): u = 'v/' + u
        else: return m.group(0)
        return f'{m.group(1)}="{esc(u)}"'
    return re.sub(r'(?<=\s)(href|src)="([^"]*)"', one, h)
class Lines(HTMLParser):
    """The text an opened row shows, a line of the notes on a line, each with the id of the note line it is on (the
    innermost data-l around its first words)"""
    BLOCK = {'p', 'li', 'ul', 'ol', 'h2', 'h3', 'h4', 'div', 'section', 'summary', 'details', 'br', 'td', 'tr'}
    VOID = {'br', 'img', 'hr', 'input', 'wbr', 'source', 'link', 'meta'}
    def __init__(self): super().__init__(); self.out, self.words, self.id, self.ids = [], [], '', []
    def line(self):
        t = re.sub(r'\s+', ' ', ''.join(self.words)).strip()
        if t: self.out.append([self.id, t])
        self.words, self.id = [], ''
    def handle_starttag(self, tag, at):
        if tag in self.BLOCK: self.line()
        if tag not in self.VOID: self.ids.append(dict(at).get('data-l'))
    def handle_endtag(self, tag):
        if tag in self.BLOCK: self.line()
        if tag not in self.VOID: self.ids.pop()
    def handle_data(self, d):
        if not ''.join(self.words).strip() and d.strip(): self.id = next((x for x in reversed(self.ids) if x), '')
        self.words.append(d)
NOTES, _gaps = {'v': {}, 'e': {}}, []
for v in shown:
    f, rec = os.path.join(out, 'v', f'{v}.html'), {}
    if os.path.exists(f):
        h = _without(_inner(open(f, encoding='utf-8').read(), '<div class="notes" id="notes">', f'v/{v}.html'), {'pre', 'src'}, f'v/{v}.html')
        p = Lines(); p.feed(h); p.close(); p.line()
        if p.ids: sys.exit(f'build_site.py: v/{v}.html: its notes are unbalanced')
        rec['h'], rec['l'] = _for_timeline(h, v), p.out
        # every line id the notes show has its text in the file, and the reverse (so counts and stops can't drift apart)
        shown_ids, line_ids = set(re.findall(r'\sdata-l="([^"]+)"', h)), {i for i, _ in p.out if i}
        if shown_ids != line_ids: _gaps.append(f'{v}: line ids with no text {sorted(shown_ids - line_ids)}, text with no line {sorted(line_ids - shown_ids)}')
        # and every tagged line is one of them, or a line joined into one (data-also)
        joined = {a for x in re.findall(r'\sdata-also="([^"]+)"', h) for a in x.split()}
        _gaps += [f'{v}: tagged line {sl} not in its notes' for sl in SHOWN_TAGS.get(v, {}) if sl not in shown_ids | joined]
    else: rec['l'] = []
    if v in P.LINES: rec['l'] += [['', t] for t in (re.sub(r'\s+', ' ', x).strip() for x in md_plain(P.LINES[v]['text']).split('\n')) if t]
    NOTES['v'][v] = rec
_gaps += [f'{v}: a row that opens, with no notes' for v in ALL if not NOTES['v'].get(v, {}).get('h', '').strip()]
# The stepper (site.js, plans/reading.md phase 3) stops once on each matching line, by its id: an id on two lines of a
# patch would be one stop counted twice. And each tag's number in the Filter panel is the lines the stepper counts for it
# picked alone, the lines of the rows that open: the two counted apart here, from the panel's side and from this file's
_gaps += [f'{v}: line id {i} on two lines' for v, r in NOTES['v'].items() for i, n in collections.Counter(i for i, _ in r['l'] if i).items() if n > 1]
_by_lines = collections.Counter(k for v, r in NOTES['v'].items() if r.get('h') for i, _ in r['l'] if i for k in SHOWN_TAGS.get(v, {}).get(i, ()))
_gaps += [f'tag {k}: the Filter panel says {TAG_VERSIONS[k]} lines, the notes file has {_by_lines[k]}'
          for k in set(_by_lines) | {k for t in SHOWN_TAGS.values() for ks in t.values() for k in ks} if _by_lines[k] != TAG_VERSIONS[k]]
_evs = open(os.path.join(out, 'events.html'), encoding='utf-8').read()
for e in events:
    _s = _inner(_evs, f'<section class="ev-src" id="{ev_slug(e["marker"])}">', 'events.html')
    _h = _s.find('<h2')
    _s = _s[:_h] + _s[_element_end(_s, _h, 'events.html'):] if _h >= 0 else _s
    # an in-page link goes to the events page (here it would change the timeline's address)
    NOTES['e'][ev_slug(e['marker'])] = re.sub(r'(?<=\s)href="#', 'href="events.html#', _s).strip()
if _gaps:
    print('\n'.join(_gaps[:40]))
    sys.exit(f'build_site.py: {len(_gaps)} problem(s) with data/notes.json')
_nj = json.dumps(NOTES, ensure_ascii=False, separators=(',', ':'))
open(os.path.join(out, 'data', 'notes.json'), 'w', encoding='utf-8', newline='\n').write(_nj)
# as sent (GitHub Pages compresses it): near 500 KB, the plan's size (plans/reading.md, Decided); past NOTES_KB the build
# stops, so the file every reader loads can't grow unnoticed. Raise it on purpose if the notes outgrow it
import gzip
NOTES_KB = 550
_sent = len(gzip.compress(_nj.encode('utf-8'), 6)) // 1024
print(f'notes.json: {len(NOTES["v"])} versions, {len(NOTES["e"])} events, {sum(len(r["l"]) for r in NOTES["v"].values())} lines;'
      f' {len(_nj.encode("utf-8")) // 1024} KB, {_sent} KB as sent')
if _sent > NOTES_KB: sys.exit(f'build_site.py: data/notes.json is {_sent} KB as sent, over {NOTES_KB} KB (NOTES_KB)')
# (search.json, which the search read before notes.json, gone from an output folder built before, so it can't be
# published stale)
if os.path.exists(os.path.join(out, 'data', 'search.json')): os.remove(os.path.join(out, 'data', 'search.json'))
print('links to our own copies:', _swapped, "; Funcom forum threads still linked outside:", len(_outside), '; post anchors our copies lack:', len(set(_dropped)))
for _u in sorted(set(_dropped)): print('  no such post in our copy:', _u)
for _p, _u in sorted(set(_outside)): print('  outside:', _p, _u)
for _m, _what, _u in _unnamed: print(f'event whose note does not name {_what}: {_m} | {_u}')
print('wrote', len(ALL), 'version pages and a timeline of', len(shown), 'versions and', len(events), 'events to', out)
