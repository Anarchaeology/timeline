# Four more tags: PvP, Armor, Side, Research (owner's go-ahead, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. Each reader handles one tag,
reading a candidate file and writing one results file. Common to all:

- Input `harvest/tags/review_in/<tag>.tsv` (or `<tag>_N.tsv`; tab-separated, UTF-8): columns `id`, `section` (nearest
  heading above), `text`, `names found` (names from the game's data or earlier lookups, when any). The candidates come
  from a deliberately loose word net, so many are noise. For context, all lines are in `harvest/tags/lines.tsv` in order.
- Game data tool (local; run from the repository's root folder):
  `python -I tools/aodb_find.py harvest "Name"` says what a thing is (weapon, armour/perk, implant, spirit, nano) and who
  may use it. Don't use the web.
- Output `harvest/tags/results/<tag>_N.tsv` (tab-separated, UTF-8, header) `id	family	value	confidence	kind	reason`,
  one row per tagged line, no tabs or line breaks in fields. `sure` when clear, `likely` for a judgement, `unsure`
  otherwise. A bare section heading with only this tag's content under it may be tagged `likely`.
- Report briefly: rows by kind, how many candidates weren't this tag, anything unsure. Don't touch other files; don't
  commit.

## PvP (family `pvp`, value `PvP`)

Player-versus-player content and rules: Notum Wars (towers, land control, tower fields, gas, controllers, SAM and
anti-air), battlestations, duels and arenas, PvP flags, titles and ranks, PvP level ranges, free-for-all areas, PvP
damage rules and caps, PvP-only balance (a nano or perk's PvP behaviour), PvP rewards and missions, org city raids by
players. Kinds: `notum wars`, `battlestation`, `duel`, `flags` (flagging, ranges, free-for-all, grace), `balance` (PvP
damage and PvP-only effects), `rewards` (titles, tokens, victory points, PvP missions), `other`. Not this tag: Alien
raids on cities (unless players attack), PvM, a "tower" that is a building or a mob, "flag" in other senses.

## Armor (family `armor`, value `Armor`; owner: "Armor", not "Armour")

Worn, non-weapon, non-implant equipment: armour pieces and sets (OFAB, Alien armour, Shadowlands armour, Combined
armour, Arithmetic, Primus, Carbonum, Spirit armour, profession armour...), and other worn slots: rings, bracers,
belts, necklaces, HUDs, back items, cloaks, shoulderpads, social clothing. Kinds: `set` (an armour set or family),
`piece` (one item), `jewellery` (rings, bracers, necklaces), `utility` (HUDs, belts, back items, deck slots), `social`
(social/cosmetic clothing), `rules` (AC, armour requirements and slots in general), `other`. Not this tag: weapons,
implants and spirits, shields (they are weapon-slot items), "AC" meaning an attack-type stat on a nano unless the line
is about armour. Use the tool when unsure whether a named item is armour.

## Side (family `side`, value one of `Omni`, `Clan`, `Neutral`, `;`-separated when several)

Lines about one side or the sides: side-only items, nanos and quests; side cities and areas; Omni-Tek and Clan
content; faction standing; side changes; the Omni/Clan conflict and ceasefires; neutral-only things. Tag the side(s)
the line is about ("Omni and Clan players can now..." gets `Omni;Clan`). A line about all three sides equally gets all
three only if sides are the point of it. Kinds: `items` (side-only items or rewards), `places` (cities, outposts,
areas), `story` (the conflict, events, letters), `faction` (standing, changing side), `pvp` (side vs side), `other`.
The Shadowlands factions count, but not as tags of their own (owner): a line about the Redeemed gets `Clan`, a line
about the Unredeemed gets `Omni`. Not this tag: monster "factions", "side" in other senses ("left side").

## Research (family `research`, value `Research`)

Lost Eden research: personal and global research, research lines and their levels, research XP, research procs
(Thermal Reprieve, Anatomic Blight and other named procs; the `names found` column lists known ones), Apotheosis.
Kinds: `personal`, `global`, `procs`, `xp` (research XP and caps), `other`. Not this tag: tradeskill or scientific
"research" in story text, the Research Attunement Device's tradeskill effect unless about research, perks.
