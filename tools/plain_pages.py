# Plain pages for every version, to settle what the /patch-notes pages say and in what order before any era styling:
#   python -I plain_pages.py HARVEST OUT
# Reads HARVEST/notes (extract_notes.py), HARVEST/inventory/public_lines.tsv (the line shown for each version without
# notes, written by hand and reviewed by the owner) and HARVEST/launcher. Writes OUT/<v>.html for every version with a
# page, OUT/index.html (the version list), OUT/sources.html (how the notes were found), OUT/copies.csv (every copy
# found, for anyone checking the work) and OUT/text.html (one example of each kind of text these pages add to
# Funcom's, for the owner to check: the owner reviews every kind of wording before it goes public).
# What a version page shows:
#   - the version and its date, with a short note on where the date comes from
#   - its notes as Funcom wrote them: the fullest copy; another copy that differs is folded away under it, or, where
#     inventory/combined_notes.json has one, one note combined from all of them (owner, 5 Dec 2026)
#   - for a list Funcom dated but didn't number, a line saying why it is on this page
#   - later updates made while the version was live that have no version number of their own
#   - one source line per set: the earliest copy, linked, and the other kinds of places the same text appeared
#   - for a version without notes, its line from public_lines.tsv (test builds are not listed: owner, 5 Dec 2026)
# The site speaks without "we": no first person anywhere on it.
import sys, os, re, json, html, csv, collections
from datetime import datetime

harvest, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
def esc(s): return html.escape(str(s))
def nice(d):
    try: return datetime.strptime(d, '%Y-%m-%d').strftime('%#d %B %Y' if os.name == 'nt' else '%-d %B %Y')
    except ValueError: return d

order = [r['version'] for r in csv.DictReader(open(os.path.join(harvest, 'notes', 'summary.tsv'), encoding='utf-8'), delimiter='\t')]
J = {v: json.load(open(os.path.join(harvest, 'notes', 'versions', f'{v}.json'), encoding='utf-8')) for v in order}
# The notes cleaned for reading (tools/clean_notes.py; owner, 5 Dec 2026): where a version has a file in
# HARVEST/notes/clean, its sets are shown from it as they are, one line per line with its own id and kind (h heading,
# p paragraph, - bullet, -- one level in, x not shown); the scraped text above stays the record (build_site.py checks
# the cleaned words against it). A version without one is shown from the scraped text by the rules below.
# (the reader, and the rule for a line left out, are shared with tags_merge.py: clean_rows.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_rows import load_clean, left_out
_cd = os.path.join(harvest, 'notes', 'clean')
CLEAN = {f[:-3]: load_clean(os.path.join(_cd, f)) for f in os.listdir(_cd) if f.endswith('.md')} if os.path.isdir(_cd) else {}
LINES = {r['version']: r for r in csv.DictReader(open(os.path.join(harvest, 'inventory', 'public_lines.tsv'), encoding='utf-8'), delimiter='\t')}
missing = [v for v in order if not J[v]['notes'] and v not in LINES]
if missing: print('no notes and no public line:', ', '.join(missing))
PAGE = {v for v in order if J[v]['notes'] or LINES.get(v, {}).get('show') == 'page'}
UNDER = collections.defaultdict(list)
for v, r in LINES.items():
    if r['show'].startswith('under:'): UNDER[r['show'][6:]].append(v)
# a number never live (13.3, or 14.2, whose first live release was 14.2.1) has no row: its line shows under the date of
# the first live version after it, so a reader wondering where it went finds out (owner, 5 Dec 2026)
ON = collections.defaultdict(list)
for v, r in LINES.items():
    if r['show'].startswith('on:') and r['text']: ON[r['show'][3:]].append(v)
_lost = [f"{v} ({LINES[v]['show']})" for v in LINES if LINES[v]['show'].startswith(('on:', 'under:'))
         and LINES[v]['show'].split(':', 1)[1] not in PAGE]
if _lost: sys.exit('plain_pages.py: public_lines.tsv sends these to a version with no page: ' + ', '.join(_lost))

launcher_title = {}
for n in range(1, 52):
    p = os.path.join(harvest, 'launcher', f'{n}.html')
    if os.path.exists(p):
        m = re.search(r'<h3>(.*?)</h3>', open(p, encoding='utf-8', errors='replace').read(), re.S)
        launcher_title[n] = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''

# --- where a copy came from, in words a reader understands; copies of one page are one place ---
def funcom_page(path):
    if re.search(r'/inproduction/live(?:/|/index\.html)?$', path): return '"On Live Server" page'
    if re.search(r'/live/old(?:/|/index\.html|/archive\.html)?$', path): return 'notes archive'
    if 'messages/patch' in path: return '"Patch messages" page'
    if 'losteden' in path: return 'archived Lost Eden notes'
    m = re.search(r'/old/([\d_]+)(?:\.html)?$', path)
    if m:
        v = '.'.join(m.group(1).strip('_').split('_'))
        v = {'1.6.3.0': '16.3.0'}.get(v, v)
        return f'archived {v} notes'
    return 'website'
def place(s):
    w = s['where']
    m = re.match(r'launcher (\d+)$', w)
    if m: return ('launcher', f"Funcom's launcher, \"{launcher_title.get(int(m.group(1)), '')}\" page")
    m = re.match(r'launcher copy \d+(?: \(patch_id=(\d+)\))?', w)
    if m: return ('launcher', f"Funcom's launcher" + (f", \"{launcher_title.get(int(m.group(1)), '')}\" page" if m.group(1) else ''))
    m = re.match(r'funcom (\S+) \(', w)
    if m:
        p = funcom_page(m.group(1).rstrip('/'))
        return ('funcom', "Funcom's website" + (f', {p}' if p != 'website' else ''))
    m = re.match(r'grey article \d+(?:: (.*))?', w)
    if m: return ('grey', f"Funcom's website, news article" + (f' "{m.group(1)}"' if m.group(1) else ''))
    m = re.match(r'thread \d+ post \d+ \(([^,]*), ([^)]*)\): (.*)', w)
    if m: return ('forum', f"Funcom's forum, {m.group(1)} board, \"{m.group(3)}\"")
    m = re.match(r'forums\.funcom\.com/t/[^/]+/\d+ post \d+ \(([^)]*)\): (.*)', w)
    if m: return ('forum', f"Funcom's forum, \"{m.group(2)}\"")
    m = re.match(r'forum 2001-03 \S+ \(([^,]*), ([^)]*)\): (.*)', w)
    if m: return ('forum', f"Funcom's forum, {m.group(1)} board, \"{m.group(3)}\"")
    # Funcom's posts in its Discord server, copied by hand by the owner (extract_notes.py, harvest/discord)
    if w.startswith("Funcom's Discord server"): return ('discord', "Funcom's Discord server")
    m = re.match(r'(?:www\.)?(\S+?) \(', w)
    return ('fansite', f'the fan site {m.group(1) if m else w}')

KIND = {'launcher': "on Funcom's launcher", 'funcom': "on Funcom's website", 'forum': "on Funcom's forum",
        'grey': "in a news article on Funcom's website", 'discord': "in Funcom's Discord server", 'fansite': 'on a fan site'}
def source_line(srcs, n=None):
    groups = collections.OrderedDict()
    for s in sorted(srcs, key=lambda s: s['date'] or '9999'):
        groups.setdefault(place(s), []).append(s)
    (kind, first_name), first = next(iter(groups.items()))
    lead = first[0]
    when = (f", posted {nice(lead['date'])}" if lead['source'] in ('forum', 'discord') else f", as saved {nice(lead['date'])}") if lead['date'] else ''
    link = f'<a href="{esc(lead["url"])}">{esc(first_name)}</a>' if lead.get('url') else esc(first_name)
    others = {k for (k, _) in list(groups)[1:] if k != kind}
    # a combined note (extract_notes.py, inventory/combined_notes.json): a copy that added nothing counts as a place
    # it also appeared; one that added lines is named, linked, in the note that follows instead
    parts = (n or {}).get('combined_from', [])
    if parts and not n.get('combined'): others |= {place(s)[0] for p in parts for s in p['sources']} - {kind}
    also = [KIND[k] for k in KIND if k in others]
    o = f'<p class="src">Source: {link}{esc(when)}.'
    if also: o += ' Also ' + esc(', '.join(also[:-1]) + (' and ' if len(also) > 1 else '') + also[-1]) + '.'
    if n and n.get('combined'): o += ' ' + combined_html(n)
    return o + '</p>'
def combined_html(n):
    """A combined note's line saying what it was made from: "{set:N}" names set N's first copy, linked;
    "{set:N|words}" links those words to it instead."""
    links = {}
    def part(m):
        p = next((p for p in n['combined_from'] if p['set'] == int(m.group(1))), None)
        if p is None: sys.exit(f'plain_pages.py: {SHOWING[0]}\'s combined note names {m.group(0)}, which is not one of the sets it was made from')
        s = sorted(p['sources'], key=lambda s: s['date'] or '9999')[0]
        label = m.group(2) or place(s)[1]
        if not s.get('url'): return label
        k = f'\x00{len(links)}\x00'; links[k] = f'<a href="{esc(s["url"])}">{esc(label)}</a>'; return k
    h = line_html(re.sub(r'\{set:(\d+)(?:\|([^}]*))?\}', part, n['combined']))
    for k, a in links.items(): h = h.replace(esc(k), a)
    return h

# a source's own list marks: "- ", "-Text" (12.2.7, 15.9), "* " (17.10.2), and the sub-items under an item: "-- "
# (18.4.5), "o " (11.1, 11.3), and "§ " under an "o " (11.3)
MARK = re.compile(r'(-- |- |\* |o (?=[A-Z"/])|§ |-(?=[A-Z"]))')
RUN = re.compile(r'(?<=[.!?:])\s+-\s+(?=[A-Z"])')       # "...properly. - The timed city upkeep warning..."
TIDIED, SHOWING = {}, ['']        # (version, line id) -> (how, words), for every row tidy() joined or split
def tidy(text):
    """[[line number, indent, is an item, words, part, joined line numbers, lines whose start joined it]] as the notes show: the words and the line
    numbers left as saved (owner, 3 Dec 2026). A source's own list marks show as items (MARK); a line that only
    finishes the sentence of the one before (cut at the source's line width) joins it, its number kept on the row (old
    links and its tags still find it); items run together on one line show one by one, numbered as parts of it
    (14.6's line 1/29: 1/29, 1/29.2, ...). build_site.py lists every join and split in inventory/tidied.tsv."""
    rows, dash, o_ind = [], None, None
    raw = text.split('\n')
    for n, l in enumerate(raw):
        ind = (len(l) - len(l.lstrip(' '))) // 2
        l = l.strip()
        prev = raw[n - 1].strip() if n else ''
        if (rows and re.match(r'[a-z]', l) and len(prev) >= 30 and not re.search(r'[.!?:;)]$', prev)
                and not re.fullmatch(r'\*\*[^*]+\*\*:?', prev) and not MARK.match(l)):
            first, *rest = RUN.split(l)
            rows[-1][3] += ' ' + first
            if rest: rows[-1][6].append(n); rows += [[n, rows[-1][1], True, r, k + 1, [], []] for k, r in enumerate(rest)]
            else: rows[-1][5].append(n)
            continue
        m = MARK.match(l)
        mk = m.group(1) if m else ''
        if mk == '-- ': ind += 1
        elif mk == 'o ': ind = o_ind = ind if dash is None else dash + 1
        elif mk == '§ ': ind = (o_ind if o_ind is not None else ind) + 1
        elif mk: dash = ind
        parts = RUN.split(l[m.end():]) if m else [l]
        rows += [[n, ind, bool(m), p, k + 1, [], []] for k, p in enumerate(parts)]
    return rows

def text_html(text, date='', at=None):
    # at = (set number, number of the text's first line): each line's element carries its id within the version,
    # data-l="set/line", the same numbering as the tags (note_lines.py), so the timeline can mark tagged lines
    o, stack, rows = [], [], tidy(text)
    for n, ind, item, l, part, also, took in rows:
        lid = f'{at[0]}/{at[1] + n}{f".{part}" if part > 1 else ""}' if at else ''
        dl = (f' data-l="{lid}"' + (f' data-also="{" ".join(f"{at[0]}/{at[1] + x}" for x in also)}"' if also else '')) if at else ''
        if at and (also or took or part > 1):      # for build_site.py's list of them, inventory/tidied.tsv
            TIDIED[(SHOWING[0], lid)] = ('; '.join([f'joined {at[0]}/{at[1] + x}' for x in also]
                                                   + [f'the start of {at[0]}/{at[1] + x} joined' for x in took]
                                                   + ([f'part {part} of {lid.split(".")[0]}'] if part > 1 else [])), re.sub(r'\*\*', '', l))
        l = re.sub(r'^\*([A-Za-z][^*]{0,58}[^*.!?])\*(:?)$', r'**\1**\2', l)   # a heading in single asterisks (18.3's "*The Mail System*"),
        # not an example command in them (14.0's "*/org startvote ...*": code review of #11)
        if l.count('**') == 1 and (l.startswith('**') or l.endswith('**')):   # a bold opened and never closed (11.3), or
            rest = l.strip('*')                                       # closed and never opened (18.8.16's "Holiday Update:**"):
            # a short line is a heading ("Graphics, Sound and Gui."), else the stars go
            l = f'**{rest}**' if len(rest) <= 40 else MARK.sub('', rest, count=1) if MARK.match(rest) else rest
        body = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', esc(l))
        # the launcher's bold in single asterisks ("*Note*:"), as <strong>: bold, but never taken for a heading the way a
        # whole line in <b> is (code review of #11: 14.0's example commands and 14.4.2's command notes looked like headings)
        body = STAR_BOLD.sub(r'<strong>\1</strong>', body)
        # the launcher's own link markup ("here":http://...): a link to the Wayback Machine's copy nearest the notes'
        # date (the pages it names are gone), else just its words ("player feedback":email:..., relative links)
        wb = f"https://web.archive.org/web/{date.replace('-', '')}/" if date else 'https://web.archive.org/web/'
        body = re.sub(r'&quot;([^&]+)&quot;:(https?://[^\s<]+?)(?=[.,;)]?(?:\s|$))', lambda m: f'<a href="{wb}{m.group(2)}">{m.group(1)}</a>', body)
        body = re.sub(r'&quot;([^&]+)&quot;:(?:email:|/)\S+?(?=[.,;)]?(?:\s|$))', r'\1', body)
        want = ind + 1 if item else 0
        while len(stack) > want: o.append('</ul>'); stack.pop()
        while len(stack) < want: o.append('<ul>'); stack.append(1)
        o.append(f'<li{dl}>{body}</li>' if item else (f'<h4{dl}>{re.fullmatch(r"<b>(.*)</b>:?", body).group(1)}</h4>' if re.fullmatch(r'<b>.*</b>:?', body) else f'<p{dl}>{body}</p>'))
    o += ['</ul>'] * len(stack)
    return '\n'.join(o)

def clean_inline(t, date=''):
    """a cleaned line's markup: **bold**, [words](link) (to the Wayback Machine's copy nearest the notes' date), \\* a star"""
    h = esc(t.replace('\\*', '\x00'))
    h = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', h)
    wb = f"https://web.archive.org/web/{date.replace('-', '')}/" if date else 'https://web.archive.org/web/'
    h = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{wb if m.group(2).startswith("http") else ""}{m.group(2)}">{m.group(1)}</a>', h)
    return h.replace('\x00', '*')
def clean_html(rows, date=''):
    o, stack = [], []
    for r in rows:
        if r['kind'] == 'x': continue
        dl = f' data-l="{r["id"]}"' + (f' data-also="{" ".join(r["also"])}"' if r['also'] else '')
        if r['also'] or '.' in r['id'].split('/')[1]:
            TIDIED[(SHOWING[0], r['id'])] = ('; '.join([f'joined {a}' for a in r['also']] + ([f'part {r["id"].split(".")[1]} of {r["id"].split(".")[0]}'] if '.' in r['id'].split('/')[1] else [])),
                                             re.sub(r'\*\*', '', r['text']))
        body = clean_inline(r['text'], date)
        want = r['ind'] + 1 if r['kind'] == 'li' else 0
        while len(stack) > want: o.append('</ul>'); stack.pop()
        while len(stack) < want: o.append('<ul>'); stack.append(1)
        o.append(f'<li{dl}>{body}</li>' if r['kind'] == 'li' else f'<h4{dl}>{body}</h4>' if r['kind'] == 'h' else f'<p{dl}>{body}</p>')
    o += ['</ul>'] * len(stack)
    return '\n'.join(o)
def vlink(v): return f'<a href="{esc(v)}.html">{esc(v)}</a>' if v in PAGE else esc(v)
def line_html(t):
    """A hand-written line: [label](version) links that version's page, [label](https://...) links out."""
    parts, i = [], 0
    for m in re.finditer(r'\[([^\]]+)\]\(([^)]+)\)', t):
        parts.append(esc(t[i:m.start()]))
        label, target = m.group(1), m.group(2)
        if target.startswith('http'): parts.append(f'<a href="{esc(target)}">{esc(label)}</a>')
        else: parts.append(f'<a href="{esc(target)}.html">{esc(label)}</a>' if target in PAGE else esc(label))
        i = m.end()
    return ''.join(parts) + esc(t[i:])

# --- the lines these pages add to Funcom's text ---
LEAD = "Funcom dated these notes but didn't number them. "
def match_line(filed, v):
    if filed.startswith('named, moved from the launcher'):
        m = re.search(r'"([\d.]+)" heading: .*? posted it on (.+?), ', filed)
        return (f'Funcom\'s launcher lists these under {m.group(1)}, but Funcom\'s forum posted them on {m.group(2)}, '
                f'the day {v} came out.') if m else ''
    if filed.startswith('named, step:'):
        return f"A step of {v} on Funcom's test server; the last step, {v}3, went live as {v}."
    m = re.match(r'dated list, (.*)', filed)
    if not m: return ''
    why = m.group(1)
    if why == 'probably': return LEAD + f"The {v} patch is the closest in date."
    if why == 'possibly': return LEAD + f"The {v} patch is the closest in date, though they could also belong to a neighbouring version."
    if why == 'decided': return LEAD + 'They are placed here from their date and what they describe.'
    if why == 'the day it came out': return LEAD + f"That's the day {v} came out."
    if why == 'same day as its patch file': return LEAD + f"The {v} patch is from the same day."
    m = re.match(r'(\d+) days? (before|after) its patch file', why)
    if m:
        n, before = int(m.group(1)), m.group(2) == 'before'
        when = ('the next day' if before else 'the day before') if n == 1 else (f'{n} days later' if before else f'{n} days earlier')
        return LEAD + f"The {v} patch is from {when}."
    return LEAD

DATE_FROM = {'patch file': 'the day Funcom put the patch on its download server',
             'notes posted': 'the day Funcom posted the notes',
             'in the notes': "the date in Funcom's notes",
             'listed': "the date of Funcom's news post",
             'decided': 'from several sources',     # (owner, 7 Dec 2026: not "worked out", which foregrounds the work)
             'saved by': 'estimate: it came out on or before this day, the date of the earliest saved copy of its notes',
             'on or before': 'estimate: it came out on or before this day',
             'first post': 'estimate: the date of the first forum thread about it',
             'test thread': 'estimate: it went live on or after this day, the date of the first test-server thread about it'}
# how a version's date is known, where the general wording says less (inventory/date_notes.tsv: 11.5.2's June page)
_dn = os.path.join(harvest, 'inventory', 'date_notes.tsv')
DATE_NOTES = {r['version']: r['date_note'] for r in csv.DictReader(open(_dn, encoding='utf-8'), delimiter='\t')} if os.path.exists(_dn) else {}
def date_why(v, how):
    if LINES.get(v, {}).get('date_note'): return LINES[v]['date_note']
    if DATE_NOTES.get(v): return DATE_NOTES[v]
    # a "saved by" date brought back to the version after it (extract_notes.py: "saved by, before 12.6")
    if how.startswith('before '): return f'estimate: it came out on or before this day, since {how[7:]} came after it'
    return DATE_FROM.get(how, how)
LATER_HEAD = 'Later updates while {v} was live'
LATER_NOTE = 'Changes Funcom made while this version was live, without a patch number of their own, most of them to the game servers only.'
OTHER_COPY = 'Another copy of these notes, which differs: {place}'
OTHER_UPDATE = 'Another copy of this update, which differs'
# changes another copy has that the notes above lack (extract_notes.py: neither copy holds all of the other)
EXTRA_LINES = 'Also in another copy of these notes, but not in the one above:'
# a version whose notes go on to repeat another version's: how many of its own lines come first, and whose notes the
# rest repeats (content audit; owner, 1 Dec 2026: the launcher lists 17.5's whole content list under 17.5.1's two fixes)
# (18.3.1: owner, 5 Dec 2026; 13.0.3, its Fixer section, all three of which came with 13.0: owner, 7 Dec 2026, code review of #30)
# (one line: clean_notes.py reads it with a one-line pattern)
REPEATS = {'17.5.1': (2, '17.5'), '18.3.1': (22, '18.3'), '13.0.3': (8, '13.0')}
REPEAT_NOTE = "The rest of Funcom's list repeats the notes of {v}"
# a version cut short this way is shown from its cleaned notes, the repeated lines marked x there: so the pages and the
# tags (tags_merge.py, which reads only the cleaned notes) agree on which lines are left out (code review of #20)
_rep_raw = [v for v in REPEATS if v not in CLEAN]
if _rep_raw: sys.exit(f'plain_pages.py: {", ".join(_rep_raw)} repeat another version\'s notes but have no cleaned notes: '
                      'write them (tools/clean_notes.py), the repeated lines marked x')
# Funcom's launcher marked bold with single asterisks ("*Note*: This is only the changes...", a nano's name in 17.7.1):
# shown bold, as the launcher did, not with its stars (owner, 5 Dec 2026)
STAR_BOLD = re.compile(r'(?<![*\w])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![*\w])')
DROPPED = {}         # version -> the ids of the lines left out (build_site.py: no tags, no rows for them): clean_rows.left_out
TEST_HEAD = 'Test builds'

PAGE_TOP = ('<!doctype html><meta charset="utf-8"><title>{title}</title><link rel="stylesheet" href="plain.css">'
            '<p class="back"><a href="index.html">all versions</a> · <a href="sources.html">how these notes were found</a></p>')
used = collections.OrderedDict()           # kind of added text -> (first version it appears on, the text)
def note(kind, v, text): used.setdefault(kind, (v, text))

# Funcom's preamble: a heading or opening line that only repeats the version and date ("Changes from 12.70-12.80",
# "Update Thursday December 11th 2003: Version 15.3.2", "Patch Date: June 29, 2015"). It stays on the version's own
# page; the timeline's open view hides it, since its row already gives both (owner, 1 Dec 2026: easier to browse).
# One that names another version stays everywhere ("Release Notes for Version 14.4.2" on 14.4, "18.3.9/18.3.10").
# "Version 15.4.0" is 15.4, and "Changes 08.02.02" is the notes' own date, 8 February 2002, not a version.
_MON = r'jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sep(t(ember)?)?|oct(ober)?|nov(ember)?|dec(ember)?'
_DAY = r'monday|tuesday|wednesday|thursday|friday|saturday|sunday'
_FILL = r'changes?|from|to|text|build|notes?|release|updates?|version|patch|hotfix|series|new|with|for|anarchy|online|client|side|date|v'
# And these, which say a little more but still only open the notes (owner, 3 Dec 2026: hide those too), 18.4.12's
# the header of its folded preliminary copy
PREAMBLE_ALSO = {('12.7.4', 'Changes 12.7.3-12.7.4'), ('16.4', 'Version 16.4.0 Update - Game Engine Changes'),
                 ('17.8.2', "Here are the release notes for today's update 17.8.2 (short but nice ):"),
                 ('18.4.12', '18.4.12 Preliminary Update Release Notes'),
                 # naming a second version too (owner, 3 Dec 2026: hide these as well): shared notes, and 18.8.36's
                 # moved from the launcher's 18.8.37, which the line above them says
                 ('18.3.9', '18.3.9/18.3.10 Update Notes'), ('18.3.10', '18.3.9/18.3.10 Update Notes'),
                 ('18.6.8', '18.6.7 - 18.6.8 Update Release Notes'), ('18.8.36', '18.8.37 Update Release Notes')}
def preamble(s, v, date=''):
    if (v, s.strip()) in PREAMBLE_ALSO: return True
    if not s.strip() or s.strip().startswith('- '): return False
    t = s.lower()
    own_date = date and '.'.join((date[8:10], date[5:7], date[2:4]))
    for m in re.finditer(r'(from\s+)?v?(\d+\.\d+\.\d+)', t):
        n = '.'.join(str(int(x)) for x in m.group(2).split('.'))
        if not m.group(1) and v not in (n, n.removesuffix('.0')) and m.group(2) != own_date: return False
    t = re.sub(r'\bv?\d+(st|nd|rd|th)?\b', ' ', re.sub(r'\*', '', t))
    return not re.search(r'[a-z]', re.sub(rf'\b({_MON}|{_DAY}|{_FILL})\b', ' ', t))
def lead_lines(text, v, date=''):
    """How many of the text's first lines are preamble (at most 2)."""
    end = found = 0
    for i, l in enumerate(text.split('\n')):
        if not l.strip(): continue
        if found == 2 or not preamble(l, v, date): break
        found += 1; end = i + 1
    return end

import difflib
def same_notes(a, b, strict=False):
    """Two sets are the same notes, one differing, when half or more of either one's words appear in the other in
    order (18.6.20's forum copy with its correction: yes; 18.8.36's Rubi-Ka 2019 announcement beside its notes: no)."""
    wa, wb = (re.sub(r'[^a-z0-9]+', ' ', t.lower()).split() for t in (a, b))
    m = sum(x.size for x in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks())
    # sets under different headings of Funcom's ("Changes from 12.61-12.62", "...12.62-12.63") must share most of the
    # longer one's words: a one-line step is not a copy of the notes before it
    return m >= (0.6 * max(len(wa), len(wb)) if strict else 0.5 * min(len(wa), len(wb))) and min(len(wa), len(wb)) > 0

# Funcom's own words go in a box of their own; everything written here (the line for a version without notes, where a
# set was placed and why, sources, the headings for later updates and test builds) stays outside it, plain, so it is
# never taken for a patch note (owner, 1 Dec 2026, after 14.4's caption read as one)
def funcom(h): return f'<div class="funcom">{h}</div>'

def version_body(v):
    """A version page's content after its title: the date line, the notes, later updates, test builds (also used by
    build_site.py, so the prototype shows exactly this text)."""
    j = J[v]; SHOWING[0] = v
    # a client build's own notes (18.0.4.1, 12.52.1 in Funcom's 2001 numbering) are a section of their own after the
    # version's notes, not "another copy"
    own = [n for n in j['notes'] if not n['filed'].startswith('dated update') and not n.get('build')]
    builds = [n for n in j['notes'] if not n['filed'].startswith('dated update') and n.get('build')]
    later = [n for n in j['notes'] if n['filed'].startswith('dated update')]
    how = j['date_from'].split(', ')[-1]
    SN = {id(x): k + 1 for k, x in enumerate(j['notes'])}       # set numbers as note_lines.py counts them
    o = []
    if j['date']:
        o.append(f'<p class="date">{esc(nice(j["date"]))} <span class="why">({esc(date_why(v, how))})</span></p>')
        note(f'date: {LINES.get(v, {}).get("date_note") and v or how}', v, f'{nice(j["date"])} ({date_why(v, how)})')
    for x in ON.get(v, []):
        o.append(f'<p class="match">{line_html(LINES[x]["text"])}</p>'); note('a number never live', v, LINES[x]['text'])
    if not own and v in LINES:
        o.append(f'<p class="none">{line_html(LINES[v]["text"])}</p>')
    for i, n in enumerate(own):
        src = sorted(n['sources'], key=lambda s: s['date'] or '9999')
        # a later set that is a copy of the first, differing, is folded under it; one with different content (18.8.36's
        # "Now Available: Rubi-Ka 2019", 14.5.1's list of the next day) is a section of its own
        copy = i and not n.get('extra') and same_notes(own[0]['text'], n['text'],
                                strict=bool(own[0]['heading'] and n['heading'] and own[0]['heading'] != n['heading']))
        if copy:
            summ = OTHER_COPY.format(place=place(src[0])[1])
            o.append(f'<details class="other"><summary>{esc(summ)}</summary>'); note('another copy', v, summ)
        ml = match_line(n['filed'], v)
        if n.get('extra'):
            o.append(f'<p class="match">{esc(EXTRA_LINES)}</p>'); note('lines only in another copy', v, EXTRA_LINES)
        # (not on a folded copy of notes Funcom did number: 13.9.2's dated list beside its "13.92 patch notes" post)
        elif ml and not (copy and own[0]['filed'].startswith('named')):
            o.append(f'<p class="match">{esc(ml)}</p>')
            note('placed: ' + re.sub(r'\d+ days?', 'N days', n['filed'])[:40], v, ml)
        C = CLEAN.get(v, {}).get(SN[id(n)]) if not copy else None
        if C:
            h = f'<h2>{esc(n["heading"])}</h2>' if C['title'] and n['heading'] else ''
            o.append(funcom(h + clean_html(C['rows'], n['date'] or j['date'])))
            DROPPED.setdefault(v, set()).update(left_out({0: C}))
            rep = REPEATS.get(v) if i == 0 else None
            if rep:
                summ = REPEAT_NOTE.format(v=f'[{rep[1]}]({rep[1]})'); note('repeat of another version', v, summ)
                o.append(f'<p class="match">{line_html(summ)}.</p>')
            o.append(source_line(n['sources'], n))
            note('source line' + (', also' if ' Also ' in o[-1] else '') + (', combined: ' + n['combined'][:30] if n.get('combined') else ''),
                 v, re.sub(r'<[^>]+>', '', html.unescape(o[-1])))
            continue
        pre = ' class="pre"' if (v, n['heading'].strip()) in PREAMBLE_ALSO or not copy and preamble(n['heading'], v, n['date']) else ''
        h = f'<{"h3" if copy else "h2"}{pre}>{esc(n["heading"])}</{"h3" if copy else "h2"}>' if n['heading'] else ''
        k = 0 if copy else lead_lines(n['text'], v, n['date'])
        lines = n['text'].split('\n')
        if k: h += '<div class="pre">' + text_html('\n'.join(lines[:k]), n['date'] or j['date'], (SN[id(n)], 1)) + '</div>'
        rep = REPEATS.get(v) if i == 0 and not copy else None
        if rep:           # the version's own lines, then a line pointing to the version the rest of Funcom's list repeats
            m = k + rep[0]  # (owner, 5 Dec 2026: the repeat is dropped, not folded away, so it isn't searched or tagged twice)
            o.append(funcom(h + text_html('\n'.join(lines[k:m]), n['date'] or j['date'], (SN[id(n)], k + 1))))
            summ = REPEAT_NOTE.format(v=f'[{rep[1]}]({rep[1]})'); note('repeat of another version', v, summ)
            o.append(f'<p class="match">{line_html(summ)}.</p>')
            DROPPED[v] = {f'{SN[id(n)]}/{x + 1}' for x in range(m, len(lines))}
        else:
            o.append(funcom(h + text_html('\n'.join(lines[k:]), n['date'] or j['date'], (SN[id(n)], k + 1))))
        o.append(source_line(n['sources'], n))
        note('source line' + (', also' if ' Also ' in o[-1] else '') + (', combined: ' + n['combined'][:30] if n.get('combined') else ''),
             v, re.sub(r'<[^>]+>', '', html.unescape(o[-1])))
        if copy: o.append('</details>')
    for n in builds:
        C = CLEAN.get(v, {}).get(SN[id(n)])
        body = clean_html(C['rows'], n['date'] or j['date']) if C else text_html(n['text'], n['date'] or j['date'], (SN[id(n)], 1))
        o.append(funcom(f'<h2>{esc(n["heading"] or v + "." + n["build"])}</h2>' + body))
        o.append(source_line(n['sources']))
        note('client build section', v, n['heading'])
    if later:
        o.append(f'<h2 class="later">{esc(LATER_HEAD.format(v=v))}</h2><p class="match">{esc(LATER_NOTE)}</p>')
        note('later updates', v, LATER_HEAD.format(v=v) + ' / ' + LATER_NOTE)
        prev = None
        for n in later:
            if n['heading'] == prev:
                o.append(f'<details class="other"><summary>{esc(OTHER_UPDATE)}</summary>')
                o.append(funcom(text_html(n['text'], n['date'] or j['date'], (SN[id(n)], 1)))); o.append(source_line(n['sources'])); o.append('</details>')
                note('another copy of an update', v, OTHER_UPDATE)
                continue
            prev = n['heading']
            C = CLEAN.get(v, {}).get(SN[id(n)])
            body = clean_html(C['rows'], n['date'] or j['date']) if C else text_html(n['text'], n['date'] or j['date'], (SN[id(n)], 1))
            # headed by its date as the site writes dates, not Funcom's line ("Changes 28.06.02", "Update 11.15.01",
            # "Server side only update Thursday September 11th 2003"): a date, at most with words the section's intro
            # already says (owner, 6 Dec 2026); patch-notes.csv keeps Funcom's heading in set_heading
            o.append(funcom(f'<h3>{esc(nice(n["date"]) if n["date"] else n["heading"])}</h3>' + body)); o.append(source_line(n['sources']))
    # (test builds, public_lines.tsv "under:", are no longer listed on the page they belong to: owner, 5 Dec 2026, the
    # list "doesn't seem particularly useful, just confusing"; the "under:" stays so their threads go to that page)
    return o

for v in order:
    if v not in PAGE: continue
    o = [PAGE_TOP.format(title=f'Anarchy Online {esc(v)}'), f'<h1>Anarchy Online {esc(v)}</h1>'] + version_body(v)
    open(os.path.join(out, f'{v}.html'), 'w', encoding='utf-8', newline='\n').write('\n'.join(o))

# --- the version list ---
DATE_SHORT = {'saved by': 'by {d}', 'on or before': 'by {d}', 'test thread': 'after {d}', 'first post': 'about {d}'}
INDEX_INTRO = 'The history of Anarchy Online told through its patch notes and major events.'   # the page's header (owner, 30 Nov 2026)
o = [PAGE_TOP.format(title='Timeline'), '<h1>Timeline</h1>', f'<p>{esc(INDEX_INTRO)}</p>']
note('version list intro', 'index', INDEX_INTRO)
major = None
for v in order:
    r = LINES.get(v, {})
    if r.get('show') == 'hidden' or r.get('show', '').startswith(('under:', 'on:')): continue
    if v.split('.')[0] != major:
        if major: o.append('</ul>')
        major = v.split('.')[0]; o.append(f'<h2>{esc(major)}</h2><ul class="versions">')
    j = J[v]
    d = nice(j['date']) if j['date'] else ''
    short = 'about {d}' if (r.get('date_note') or '').startswith('estimate') else DATE_SHORT.get(j['date_from'].split(', ')[-1], '{d}')
    d = short.format(d=d) if d else ''
    if v in PAGE:
        o.append(f'<li><a href="{esc(v)}.html">{esc(v)}</a> <span class="why">{esc(d)}</span></li>')
    else:
        o.append(f'<li>{esc(v)} <span class="why">{line_html(r.get("text", ""))}</span></li>')
        note(f'version list: {r.get("kind")}', v, r.get('text', ''))
o.append('</ul>')
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8', newline='\n').write('\n'.join(o))

# --- every copy found, and the page explaining where the notes come from ---
with open(os.path.join(out, 'copies.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f)
    w.writerow(['version', 'notes heading', 'where', 'date', 'link'])
    for v in order:
        for n in J[v]['notes']:
            for p in [n] + n.get('combined_from', []):          # (and the copies a combined note was made from)
                for s in sorted(p['sources'], key=lambda s: s['date'] or '9999'):
                    w.writerow([v, p['heading'], place(s)[1], s['date'], s.get('url', '')])
SOURCES = [
    ('h1', 'How these notes were found'),
    ('p', "Funcom published Anarchy Online's patch notes in several places over the years: on its website, on the "
          "game's launcher, on its forums and in news articles. Most of those pages are gone. The notes here come from "
          "copies saved by the Internet Archive's Wayback Machine, from the launcher, which still shows its notes, "
          "from fan sites that copied Funcom's notes word for word for a few patches from 2001, and from the notes "
          "Funcom posted in its Discord server for some patches from 2018 to 2021."),
    ('h2', 'One copy of each'),
    # (owner, 2 Dec 2026: the shown copy is Funcom's own where there is one; the link is the earliest copy's, saved if it was)
    ('p', "The same notes often appeared in several places, and were saved many times. Each set is shown once: from "
          "Funcom's copy where there is one, else from the fullest. The source line under it names the earliest copy, "
          "links to a saved copy of it where one exists, and says where else the same notes appeared. Where two copies "
          "differ, the lines only one of them has are added to the one shown, and the source line says so. "
          # (owner, 5 Dec 2026: the notes cleanup, harvest/notes/clean)
          "The notes keep Funcom's words, with headings, lists and capitals made consistent and major typos corrected; "
          "every corrected word is listed in [corrections.tsv](https://github.com/Anarchaeology/timeline/blob/main/harvest/notes/clean/corrections.tsv)."),
    ('h2', 'Dates'),
    # "patch" for the change and its notes, "version" for the game as it stood at a point in time (owner, 6 Dec 2026)
    ('p', "A patch's date is the day it went live, as closely as the sources show: usually the day Funcom put the "
          'patch on its download server, or the day it posted the notes. Funcom\'s FTP server, ftp.funcom.com, still lists '
          'its patch files with the day each was uploaded. Each page says where its date comes from. '
          'Where the only evidence is a saved copy, the patch came out on or before that day.'),
    ('p', "Some lists Funcom dated but didn't number. Each is placed under the patch closest in "
          'date, and the page says so.'),
    ('h2', 'Later updates'),
    ('p', 'Funcom often changed the game servers between patches without a new patch number. Those changes are '
          'listed on the page of the version that was live at the time.'),
    ('h2', 'Left out'),
    ('p', "Notes for the test server were left out, since they often changed before going live, except where they are "
          "the only record of what went live (12.5 and 12.6). Also left out: Funcom's German translations of the notes, and its forum posts announcing downtime."),
    ('h2', 'Every copy'),
    ('p', 'Every copy of the notes shown here, with its date and link where known, is listed in [copies.csv](copies.csv), '
          'for anyone who wants to check the work. Every line of the notes is also in one table, [patch-notes.csv](data/patch-notes.csv), '
          'and every patch in [patches.csv](data/patches.csv).'),
]
o = [PAGE_TOP.format(title='How these notes were found')]
for tag, t in SOURCES:
    o.append(f'<{tag}>' + re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', esc(t)) + f'</{tag}>')
open(os.path.join(out, 'sources.html'), 'w', encoding='utf-8', newline='\n').write('\n'.join(o))

# --- for the owner: one example of each kind of text these pages add, and every hand-written line ---
o = ['<!doctype html><meta charset="utf-8"><title>Text to check</title><link rel="stylesheet" href="plain.css">',
     '<h1>Text to check</h1><p>One example of each kind of text the pages add to Funcom\'s notes, with a page it appears '
     'on. Then every line written by hand for a version without notes, grouped by kind.</p>',
     '<h2>Added to the pages</h2><table>']
for kind, (v, t) in used.items():
    where = f'<a href="{esc(v)}.html">{esc(v)}</a>' if v in PAGE else f'<a href="index.html">{esc(v)}</a>'
    o.append(f'<tr><td class="why">{esc(kind)}</td><td>{line_html(t)}</td><td>{where}</td></tr>')
o.append('</table><h2>The "How these notes were found" page</h2><p><a href="sources.html">sources.html</a>, all of it.</p>')
o.append('<h2>Versions without notes</h2>')
bykind = collections.OrderedDict()
for v in order:
    if v in LINES and LINES[v]['show'] != 'hidden': bykind.setdefault(LINES[v]['kind'], []).append(v)
SHOWN = {'page': 'its own page', 'list': 'a line in the version list only', 'on': "a line under the date of the next live version's page"}
for kind, vs in bykind.items():
    where = SHOWN.get(LINES[vs[0]]['show'].split(':')[0], "not shown: its threads go to its version's page")
    o.append(f'<h3>{esc(kind)} ({len(vs)}): {esc(where)}</h3><table>')
    for v in vs:
        if LINES[v]['text']: o.append(f'<tr><td>{vlink(v)}</td><td>{line_html(LINES[v]["text"])}</td></tr>')
    o.append('</table>')
hidden = [v for v in order if LINES.get(v, {}).get('show') == 'hidden']
o.append(f'<h3>Not shown at all ({len(hidden)})</h3><p>{esc(", ".join(hidden))}: never versions (typos, guesses, '
         'questions in forum titles).</p>')
open(os.path.join(out, 'text.html'), 'w', encoding='utf-8', newline='\n').write('\n'.join(o))

open(os.path.join(out, 'plain.css'), 'w', encoding='utf-8', newline='\n').write(
    'body{font:16px/1.5 Georgia,serif;max-width:46em;margin:2em auto;padding:0 1em;color:#222;background:#fff}'
    'h1{margin-bottom:.1em}.date{margin-top:0;font-size:1.1em}.why,.src,.match,.back{color:#666;font-size:.85em}'
    'h2{margin-top:1.6em;border-bottom:1px solid #ccc}h4{margin:1em 0 .2em}.none{font-style:italic}'
    'details{margin:.4em 0;font-size:.95em}details.other{border-left:3px solid #ddd;padding-left:1em;margin-top:1.5em}'
    'summary{cursor:pointer;color:#555}ul{margin:.2em 0}ul.versions{columns:14em}'
    'table{border-collapse:collapse}td{vertical-align:top;padding:.3em .6em;border-top:1px solid #eee}')
print('wrote', len(PAGE), 'version pages,', len(used), 'kinds of added text, to', out)
