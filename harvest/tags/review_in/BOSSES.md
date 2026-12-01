# The Bosses tag (owner's ruling, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added a
**Bosses** tag: changes to the game's bosses, with dyna bosses as one kind among them.

## Input

`harvest/tags/review_in/bosses_N.tsv` (tab-separated, UTF-8): candidate lines, columns `id`, `section` (nearest heading
above), `text`. Found by a loose net: boss, dyna, camp, raid, named, well-known boss and raid names (Tarasque, the
Beast, Pandemonium, Zodiac, the Collector, Gartua, Vortexx, Alien sectors and generals, temple bosses, ...), and words
that often name bosses (lord, king, general, leader, guardian). Much of it is noise ("General Store", "org leader",
"Guardian" perk, "named" in other senses). For context, all lines are in `harvest/tags/lines.tsv` in order.

## AO-Universe, saved locally (owner: "they've written up about most bosses in their guides")

`harvest/aou/*.txt`: the text of AO-Universe's encounter guides, dyna camp pages, pocket boss guide, temple bosses and
holiday world-boss pages (first line of each file is its URL). When it isn't obvious whether a named monster is a boss,
search these, e.g. in Python or with grep -ril "ljotur" harvest/aou. Cite the file when it settles a call
("AO-Universe: classic-ao_gameplay-guides-6_dyna-camps"). Don't use the web.

## What gets the tag

A change to a boss: a new boss, its health, damage, abilities, spawning or timers, location, access, loot, quests built
around it, bugs in its fight. Kinds:
- `dyna`: dynamic outdoor camp bosses (dyna bosses; the 14.5 "Dynacamps"; named camp bosses on Rubi-Ka and in Shadowlands).
- `camp`: other outdoor boss camps (Mercenary Camp, faction boss camps, Clan/Omni boss camps).
- `dungeon`: bosses of dungeons and instances (static dungeons, Shadowlands temples, Inferno, Lost Eden, ...).
- `raid`: raid bosses (Tarasque, the Beast, Pandemonium/Zodiac, the Collector, Alien sector bosses and generals,
  Vortexx, the Xan 12-man, Dust Brigade, Notum Wars bosses, ...).
- `pocket`: pocket bosses (spawned from patterns).
- `event`: holiday and event bosses (Uncle Pumpkinhead, the birthday world bosses, the Hollow Reaper, ...).
- `other`: boss-related but none of these; say what (e.g. a general change to all bosses).

Not this tag: ordinary monsters, players' leaders, "general" in other senses, items whose only link is a boss's name,
quest NPCs who aren't fought. A loot change counts when the line is about what a boss drops. `sure` when clear,
`likely` for a judgement, `unsure` otherwise.

## Output

Write `harvest/tags/results/bosses_N.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `bosses`, `value` = `Bosses`, one row per tagged line; no tabs or line breaks in fields. Report briefly:
rows by kind, how many candidates weren't about bosses, anything unsure, and names you couldn't place. Don't touch
other files; don't commit.
