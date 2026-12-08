# The profession tags: the readers' tags (HARVEST/tags/results/batch_*.tsv) with the owner's rulings applied on top.
#   python -I tags_merge.py HARVEST
# Writes HARVEST/tags/professions.tsv: id, professions, confidence, reason. Owner's rulings (1 Dec 2026):
# - Dimach: everyone has it, but it is mainly Martial Artist, Keeper and Shade (the latter two with their own Dimach);
#   a line naming Dimach is tagged those three (Martial Artist only before Shadowlands, 15.0, when Keepers and Shades came).
# - "Martial Arts" lines (the skill, its weapons, its attacks) are about Martial Artists when no other profession is named.
# - A passing or joking mention of a profession counts ("a Complete Healing Doctor"), and so does a profession's name in an
#   item's or nano's name ("Instant Fixer Grid Conversion"): both stay tagged, as sure.
# - HARVEST/tags/results/owner_names.tsv (name, professions): a named nano, perk, proc, pet or item belongs to these
#   professions; every line naming it gets them, as sure. Empty professions: belongs to no single profession (untag
#   lines tagged only for that name).
import sys, os, re, csv, glob, collections
harvest = sys.argv[1]
T = os.path.join(harvest, 'tags')
lines = {r['id']: r for r in csv.DictReader(open(os.path.join(T, 'lines.tsv'), encoding='utf-8'), delimiter='\t')}
# the readings' ids must be the lines' ids now (note_lines.py moves them with their text and records line_ids.tsv)
import hashlib
_ids = os.path.join(T, 'line_ids.tsv')
if os.path.exists(_ids):
    _k = dict(l.rstrip('\n').split('\t') for l in list(open(_ids, encoding='utf-8'))[1:] if l.strip())
    _bad = [i for i, r in lines.items() if _k.get(i) != hashlib.sha1(re.sub(r'[^a-z0-9]+', ' ', r['text'].lower()).strip().encode()).hexdigest()[:12]]
    if _bad or len(_k) != len(lines):
        sys.exit(f'lines.tsv and line_ids.tsv disagree ({len(_bad)} ids, e.g. {_bad[:3]}): run note_lines.py first')
# A line the site leaves out (marked "x" in its cleaned notes, harvest/notes/clean/<version>.md: 17.5.1's list repeating
# 17.5's notes) gets no tags, as a line that is gone gets none: no reader sees it, and its version would count under
# tags it doesn't show (owner, 6 Dec 2026: 25 tags were off by one in the Filter panel). The readings stay as they are.
# Which lines those are: clean_rows.left_out, the rule the pages use too (a line with one part still shown keeps its
# tags; a line joined into a row marked x is left out with it: code review of #20)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_rows import load_clean, left_out
_clean = os.path.join(harvest, 'notes', 'clean')
if not os.path.isdir(_clean): sys.exit(f'tags_merge.py: no cleaned notes in {_clean}: they say which lines the site leaves out')
LEFT_OUT = {f'{f[:-3]}/{i}' for f in os.listdir(_clean) if f.endswith('.md') for i in left_out(load_clean(os.path.join(_clean, f)))}
lines = {i: r for i, r in lines.items() if i not in LEFT_OUT}
tags = {}
for f in sorted(glob.glob(os.path.join(T, 'results', 'batch_*.tsv'))):
    for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'):
        if r['id'] not in lines: continue              # a reading whose line is gone ("gone:18.4/3/14")
        tags[r['id']] = dict(ps=[p.strip() for p in r['professions'].split(';') if p.strip()], conf=r['confidence'].strip(), reason=r['reason'].strip())
vkey = lambda v: [int(x) for x in v.split('.')]
def add(i, ps, reason):
    t = tags.setdefault(i, dict(ps=[], conf='sure', reason=''))
    new = [p for p in ps if p not in t['ps']]
    t['ps'] += new
    if new or t['conf'] != 'sure': t['conf'], t['reason'] = 'sure', (reason if not t['reason'] else f'{t["reason"]}; {reason}')
n = {'dimach': 0, 'martial arts': 0, 'passing mentions': 0, 'owner names': 0}
for i, l in lines.items():
    t = l['text']
    if re.search(r'\bdimach\b', t, re.I):
        add(i, ['Martial Artist'] + (['Keeper', 'Shade'] if vkey(l['version']) >= [15, 0] else []), 'Dimach (owner: MA, Keeper, Shade)'); n['dimach'] += 1
    if re.search(r'\bmartial arts?\b', t, re.I) and not (tags.get(i) and [p for p in tags[i]['ps'] if p != 'Martial Artist']):
        add(i, ['Martial Artist'], 'Martial Arts (owner: Martial Artists unless another profession is named)'); n['martial arts'] += 1
for i, t in tags.items():
    if t['conf'] != 'sure' and re.search(r'joke|passing|NPC|pension|in passing|item name|nano can|anyone can use', t['reason'], re.I):
        t['conf'] = 'sure'; t['reason'] += ' (owner: passing mentions and item names count)'; n['passing mentions'] += 1
# names looked up on AOGalaxy (results/lookup_names.tsv; owner, 1 Dec 2026: "use aogalaxy, responsibly"): a clear answer
# tags every line naming it; a "shared" answer takes away tags a reader gave only for that name. The owner's own
# rulings (owner_names.tsv, below) come last and win.
# A "shared" answer with professions is a perk line a few professions share (owner, 1 Dec 2026: "since it's shared by
# some profs, it's relevant for those profs"): every line naming one of its perks gets all of them. A "shared" answer
# without professions (open to everyone: general and breed perks, items with no requirement) tags nobody.
_lk = os.path.join(T, 'results', 'lookup_names.tsv')
n['looked up'] = n['untagged as shared'] = 0
_lkr = list(csv.DictReader(open(_lk, encoding='utf-8'), delimiter='\t')) if os.path.exists(_lk) else []
for r in _lkr:
    if len(r['name']) < 4: continue
    # a longer looked-up name that starts with this one is its own thing: Notum Overflow (perk) is not Notum Overflow Injector
    longer = [o['name'][len(r['name']):] for o in _lkr if o['name'].lower().startswith(r['name'].lower() + ' ')]
    # and one that ends with it (tag spot-check, 1 Dec 2026): Channel Rage (Meta-Physicist) is not Rage (Enforcer)
    before = [o['name'][:-len(r['name'])] for o in _lkr if o['name'].lower().endswith(' ' + r['name'].lower())]
    rx = re.compile(''.join(f'(?<!{re.escape(x)})' for x in before) + r'\b' + re.escape(r['name']) + r'\b'
                    + ''.join(f'(?!{re.escape(x)})' for x in longer), re.I)
    ps = [p.strip() for p in (r.get('professions') or '').split(';') if p.strip()]
    shared = r['verdict'] == 'shared'
    for i, l in lines.items():
        if not rx.search(l['text']): continue
        if r['verdict'] in ('clear', 'shared') and ps:
            t = tags.get(i)
            # a reader's guess for this very name (not sure, its reason naming it) is replaced, not added to: Riot Control
            # was guessed Enforcer, the database says Soldier
            if t and t['conf'] != 'sure' and re.search(re.escape(r['name']), t['reason'], re.I):
                t['ps'], t['reason'] = [], ''
            add(i, ps, f'{r["name"]}: {", ".join(ps)} (AOGalaxy{", shared perk line" if shared else ""})'); n['looked up'] += 1
        elif r['verdict'] == 'shared' and i in tags and tags[i]['conf'] != 'sure' and re.search(re.escape(r['name']), tags[i]['reason'], re.I):
            tags[i]['ps'] = []; n['untagged as shared'] += 1
# The second reading (results/review_N.tsv, from review_in/BRIEF.md; owner, 1 Dec 2026): every line re-read with the
# game's own data at hand (tools/aodb_find.py). The patch note comes first ("if the patch note strongly indicates its
# relevant for a profession, we still have to trust it"); the data settles only what the notes leave open: a profession
# word in an item's name counts only if the item is limited to it ("MTI 99 Agent Match Pistol isn't restricted to
# agents"), guesses are checked ("Healing Staff" is a Meta-Physicist creation weapon, not a Doctor's), a breed's perk
# is a breed tag. A professions row replaces the line's set (empty: none, e.g. Dimach named only as one of the weapon
# specials in a change for everyone). Breeds and Weapons rows go to their own files.
# The families beside professions, in the order their readings are applied (owner's rulings, 1 Dec 2026, in each
# reader's brief under review_in/): breeds and weapons come with the second reading (review_*.tsv); perks (weapon
# perks moved there); weapon specials; implants & symbiants (spirits included); bosses; pets (charm in, Shadowbreeds
# out, cosmetic pets likely); tradeskills; game mechanics (doubtful ones only with theorycrafting impact; agg/def
# counts); PvP, armour, side (Omni, Clan, Neutral) and research (FOUR.md).
FAMILIES = ['breeds', 'weapons', 'perks', 'specials', 'implants', 'bosses', 'pets', 'tradeskills', 'mechanics', 'pvp', 'armor', 'side', 'research', 'utilities']
READINGS = ['review'] + FAMILIES[2:-1] + ['armour', 'utilities', 'missions', 'spotcheck', 'owner']    # utilities: that reading also corrects weapons and armor rows; owner, 1 Dec 2026: "Armor", not "Armour" (the armour readings use the British spelling)
# spotcheck_N.tsv: corrections from the tag spot-check (1 Dec 2026), each by an existing ruling; then
# owner_N.tsv, read last: the owner's rulings on the review's patterns (1 Dec 2026), as rows that add or take away tags
# Missions (owner, 5 Dec 2026): how the generated missions work (the mission terminals' missions: their rewards, rooms,
# difficulty, timers), not a mission named in passing and not the dailies; first given by the owner's tag check below
FAMILIES.append('missions')
other = {f: {} for f in FAMILIES}
n['second reading'] = 0
for f in [x for r in READINGS for x in sorted(glob.glob(os.path.join(T, 'results', f'{r}_*.tsv')))]:
    for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'):
        i, fam = (r.get('id') or '').strip(), (r.get('family') or '').strip().lower()
        if fam == 'armour': fam = 'armor'; r['value'] = 'Armor'
        if i not in lines: continue
        ps = [p.strip() for p in (r.get('value') or '').split(';') if p.strip()]
        row = dict(ps=ps, conf=(r.get('confidence') or '').strip() or 'likely', reason=(r.get('reason') or '').strip(), kind=(r.get('kind') or '').strip())
        if fam == 'professions':
            tags[i] = dict(ps=ps, conf=row['conf'], reason=row['reason'] + ' (second reading)'); n['second reading'] += 1
        elif fam in other and not ps:
            # a later reading taking a tag away (the utilities reading: owner, 1 Dec 2026, items in HUD, util, belt and
            # NCU slots are utilities, "not armor, not weapons, not implants")
            if other[fam].pop(i, None) is not None: n[f'{fam} removed by a later reading'] = n.get(f'{fam} removed by a later reading', 0) + 1
        elif fam in other and ps:
            # owner, 1 Dec 2026: "weapon perks don't count as weapons. they'd be tagged as Perks (along with other perks)"
            if fam == 'weapons' and row['kind'] == 'weapon perk':
                if i not in other['perks']: other['perks'][i] = dict(row, ps=['Perks'], conf='sure', kind='action', reason=row['reason'] + ' (read as a weapon perk)')
                continue
            # owner, 1 Dec 2026: "special attacks and skill buffs count as weapons"
            if fam == 'weapons' and row['kind'] in ('special attack', 'skill buff') and row['conf'] == 'likely':
                row['conf'], row['reason'] = 'sure', row['reason'] + ' (owner: special attacks and skill buffs count)'
            other[fam][i] = row     # perks_*.tsv is read after review_*.tsv, so the perks reading wins over a carried-over weapon perk
# Weapon specials (owner, 1 Dec 2026): Full Auto, Burst, Fling Shot, Aimed Shot, Fast Attack, Brawl, Dimach, Sneak
# Attack, Backstab - their own tag; "these wouldn't be tagged as weapons anymore, unless they also talk about a weapon".
WEAPON_WORDS = re.compile(r'weapon|pistol|rifle|shotgun|\bsmg|sub-?machine|carbine|\bbows?\b|crossbow|sword|blade|\baxe|hammer|'
                          r'\bclub|\bmace|\bstaff|knife|dagger|launcher|cannon|\bguns?\b|arrows?\b|ammo|stiletto|excalibur|tonfa', re.I)
n['weapons kept beside specials'] = n['weapons dropped for specials'] = 0
for i in other['specials']:
    w = other['weapons'].get(i)
    if not w: continue
    if other['specials'][i]['kind'] != 'only specials' and (w['kind'] in ('item', 'family', 'mechanics') or WEAPON_WORDS.search(lines[i]['text'])): n['weapons kept beside specials'] += 1
    else: del other['weapons'][i]; n['weapons dropped for specials'] += 1
# A bare section heading ("Perks", "**Pet changes:**", "**Weapon Changes**") carries no tag (owner, 1 Dec 2026: "drop
# them"): the lines under it carry their own, so it only inflated the counts.
# A sub-heading written as a list item (tag spot-check, 1 Dec 2026: "- Atrox Primary Genome", "- Agent:", "- The
# Collector", "- PvP Changes:"): a short item with no closing punctuation that ends in a colon or has more-indented
# items under it. The line list keeps no indentation, so it is read from the notes; a plain item (a weapon's name in a
# list) has neither and keeps its tags.
import json
RAW = {}
for f in glob.glob(os.path.join(harvest, 'notes', 'versions', '*.json')):
    j = json.load(open(f, encoding='utf-8'))
    for si, nn in enumerate(j['notes'], 1):
        RAW[(j['version'], si)] = nn['text'].split('\n')
def bullet_heading(i):
    v, si, li = i.rsplit('/', 2)
    ls = RAW.get((v, int(si)), [])
    if not 0 < int(li) <= len(ls): return False
    l = ls[int(li) - 1]
    m = re.match(r'(\s*)(?:-|o)\s+(.*)$', l)
    if not m: return False
    body = re.sub(r'\*\*', '', m.group(2)).strip()
    # ("- Agent - Escape nanos cancel on zoning": a heading with a change after it, kept)
    if len(body.rstrip(':')) > 45 or re.search(r'[.!?)]$', body) or ' - ' in body: return False
    if body.endswith(':'): return True
    nxt = next((x for x in ls[int(li):] if x.strip()), '')
    return len(nxt) - len(nxt.lstrip(' ')) > len(m.group(1))
def bare_heading(t):
    t = t.strip(); s = re.sub(r'\*\*', '', t).strip().rstrip(':').strip()
    if re.match(r'(-|o\s|•|/)', t) or len(s) > 45 or re.search(r'[.!?)]$', s): return False
    # and it looks like a heading: bold, ending in a colon, in title case, or naming a section ("Trade skill changes");
    # not a short note ("No loss of items until level 10", "Fixed an exploit related to implants")
    words = [w for w in re.findall(r"[A-Za-z][\w'-]*", s) if len(w) > 3]
    return (t.startswith('**') or t.endswith(':') or all(w[0].isupper() for w in words)
            or bool(re.search(r'\b(changes|updates|perks|pets|trade ?skills?|land control|player versus player)$', s, re.I)))
# The owner's tag check (results/checked_*.tsv: id, tags; owner, 5-7 Dec 2026, "inaccurate tags are probably worse than
# missing tags"): every line of 11.1 to 15.4 read by the owner on the tag check page (tools/tag_check.py), with the
# tags he left on it. Read last, after every reading and rule above: a checked line has exactly these tags, and no
# later reading or rule changes them (the names rule and the headings rule below skip it). A row is a line's whole set,
# so the file holds only lines he read through: a tag he confirmed on a later line without reading the rest of it
# (Missions on four lines after 15.4) is a reading of its own, results/missions_1.tsv, which only adds that tag.
# One rule stands over both this file and the re-reading below (owner, 7 Dec 2026, on 14.0's "Team Missions"): a
# heading on the page (kind h in the cleaned notes) carries no tag, whoever gave it one; the lines under it carry
# their own. That is the pages' own idea of a heading, not the guess bare_heading() makes from a line's look, which
# would also take the tags off a weapon's name in a list.
# A row whose id is no line now is counted when the pages leave the line out or note_lines.py marked it "gone:", and
# stops the build otherwise (code review of #29: a mistyped id was dropped without a word).
# A line is a heading only when every part of it the page shows is one (code review of #29): 18.7.4's 1/16 is the
# heading "Profession Changes" and, as 1/16.2, the Adventurer bullet under it, which keeps its tags.
_kinds = collections.defaultdict(set)
for _f in os.listdir(_clean):
    if not _f.endswith('.md'): continue
    for _s in load_clean(os.path.join(_clean, _f)).values():
        for _r in _s['rows']:
            for _i in [_r['id']] + _r['also']: _kinds[f'{_f[:-3]}/{_i.split(".")[0]}'].add(_r['kind'])
HEADS = {i for i, ks in _kinds.items() if ks - {'x'} == {'h'}}
def _rows(pattern, what):
    """the rows of results/<pattern> whose line exists, as (file, row); the others counted or refused"""
    out, stray = [], []
    for f in sorted(glob.glob(os.path.join(T, 'results', pattern))):
        for r in csv.DictReader(open(f, encoding='utf-8'), delimiter='\t'):
            i = (r.get('id') or '').strip()
            if i in lines: out.append((f, r))
            elif i in LEFT_OUT: n[f'{what} rows whose line the pages leave out'] = n.get(f'{what} rows whose line the pages leave out', 0) + 1
            elif i.startswith('gone:'): n[f'{what} rows whose line is gone'] = n.get(f'{what} rows whose line is gone', 0) + 1
            else: stray.append(f'{os.path.basename(f)}: {i}')
    if stray: sys.exit(f'tags_merge.py: {len(stray)} {what} row(s) name no line of the notes: {"; ".join(stray[:8])}')
    return out
TOPIC_FAM = {'Weapons': 'weapons', 'Weapon specials': 'specials', 'Armor': 'armor', 'Utilities': 'utilities',
             'Implants & symbiants': 'implants', 'Perks': 'perks', 'Pets': 'pets', 'Bosses': 'bosses', 'PvP': 'pvp',
             'Tradeskills': 'tradeskills', 'Research': 'research', 'Game mechanics': 'mechanics', 'Missions': 'missions'}
BREEDS, SIDES = ['Atrox', 'Nanomage', 'Opifex', 'Solitus'], ['Omni', 'Clan', 'Neutral']
PROFS = ['Adventurer', 'Agent', 'Bureaucrat', 'Doctor', 'Enforcer', 'Engineer', 'Fixer', 'Keeper', 'Martial Artist',
         'Meta-Physicist', 'Nano-Technician', 'Shade', 'Soldier', 'Trader']
def _tagset(f, r):
    ts = [t.strip() for t in (r.get('tags') or '').split(';') if t.strip()]
    _unknown = [t for t in ts if t not in TOPIC_FAM and t not in BREEDS + SIDES + PROFS]
    if _unknown: sys.exit(f'tags_merge.py: {os.path.basename(f)}, {r["id"]}: not a tag: {", ".join(_unknown)}')
    return ts
CHECKED = {r['id']: ([] if r['id'] in HEADS else _tagset(f, r)) for f, r in _rows('checked_*.tsv', 'checked')}
OWNER = 'owner: tag check'
def _set(d, i, ps, kind='', why=OWNER):
    """line i has exactly ps in this family; a reading that already said so keeps its reason"""
    if not ps: d.pop(i, None)
    elif i not in d or set(d[i]['ps']) != set(ps): d[i] = dict(ps=ps, conf='sure', kind=kind, reason=why)
    else: d[i]['conf'] = 'sure'
# The re-reading after the owner's check (results/reread_*.tsv: id, tags, reason; 7 Dec 2026): the lines after 15.4,
# which he did not read (and in reread_2.tsv, the lines 13.0 gained from its live message after his check), read again by what his check showed each tag to mean (review/retag/GUIDE.md and
# OWNER_EXAMPLES.md), each change checked by a second reader. A row gives a line's whole set of tags. Read after every
# other reading and before the owner's own lines, which nothing changes; the names rule skips a re-read line as it
# skips a checked one. The look-alike headings rule (bare_heading) skips a re-read line too: where a
# list's items are bare names (18.8.15's tower fields under "25% at 14:00 GMT"), the tag sits on the lead line, as the
# owner left it in 14.7.5, and that lead line reads as a heading.
REREAD = {r['id']: ([] if r['id'] in HEADS else _tagset(f, r), "second look after the owner's tag check: " + (r.get('reason') or '').strip())
          for f, r in _rows('reread_*.tsv', 're-read')}
for i, (ts, why) in REREAD.items():
    for lab, fam in TOPIC_FAM.items(): _set(other[fam], i, [lab] if lab in ts else [], why=why)
    _set(other['breeds'], i, [t for t in ts if t in BREEDS], why=why); _set(other['side'], i, [t for t in ts if t in SIDES], why=why)
    _set(tags, i, [t for t in ts if t in PROFS], why=why)
n["re-read after the owner's check"] = len(REREAD)
n['bare headings untagged'] = 0
for fam in other:
    for i in [i for i in other[fam] if i not in CHECKED and i not in REREAD and (bare_heading(lines[i]['text']) or bullet_heading(i))]: del other[fam][i]; n['bare headings untagged'] += 1
for i, ts in CHECKED.items():
    for lab, fam in TOPIC_FAM.items(): _set(other[fam], i, [lab] if lab in ts else [])
    _set(other['breeds'], i, [t for t in ts if t in BREEDS]); _set(other['side'], i, [t for t in ts if t in SIDES])
n['checked by the owner'] = len(CHECKED)
for fam, rows in other.items():
    with open(os.path.join(T, f'{fam}.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('id\t' + {'breeds': 'breeds', 'side': 'sides'}.get(fam, 'tag') + '\tconfidence\tkind\treason\n')
        for i in sorted(rows, key=lambda i: (vkey(i.split('/')[0]), int(i.split('/')[1]), int(i.split('/')[2]))):
            fh.write(f"{i}\t{';'.join(rows[i]['ps'])}\t{rows[i]['conf']}\t{rows[i]['kind']}\t{rows[i]['reason']}\n")
    n[fam] = len(rows)
_on = os.path.join(T, 'results', 'owner_names.tsv')
for r in csv.DictReader(open(_on, encoding='utf-8'), delimiter='\t') if os.path.exists(_on) else []:
    rx = re.compile(r'\b' + re.escape(r['name']) + r'\b', re.I)
    ps = [p.strip() for p in (r.get('professions') or '').split(';') if p.strip()]
    for i, l in lines.items():
        if i in CHECKED or i in REREAD or not rx.search(l['text']): continue      # (a re-read row is the line's whole set too: code review of #29)
        if ps: add(i, ps, f'{r["name"]} (owner: {", ".join(ps)})'); n['owner names'] += 1
for i in [i for i in tags if i not in CHECKED and i not in REREAD and tags[i]['ps'] and (bare_heading(lines[i]['text']) or bullet_heading(i))]: tags[i]['ps'] = []; n['bare headings untagged'] += 1
for i, ts in CHECKED.items(): _set(tags, i, [t for t in ts if t in PROFS])
with open(os.path.join(T, 'professions.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('id\tprofessions\tconfidence\treason\n')
    for i in sorted(tags, key=lambda i: (vkey(i.split('/')[0]), int(i.split('/')[1]), int(i.split('/')[2]))):
        if tags[i]['ps']: f.write(f"{i}\t{';'.join(tags[i]['ps'])}\t{tags[i]['conf']}\t{tags[i]['reason']}\n")
import collections
print(len([t for t in tags.values() if t['ps']]), 'tagged lines;', dict(collections.Counter(t['conf'] for t in tags.values() if t['ps'])), '| rulings applied:', n)
