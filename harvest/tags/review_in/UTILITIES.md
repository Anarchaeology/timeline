# The Utilities tag, and correcting Weapons and Armor (owner's rulings, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner explained the
in-game "weapon" tab: weapons go in the left or right hand, but the same tab has 3 HUD slots, 3 UTIL slots, a belt slot
and 6 NCU slots. Items for those slots are **Utilities**: "not armor, not weapons, not implants". Earlier readers
sometimes tagged utilities as Weapons (the game data classes every weapon-tab item as "weapon") or as Armor (under an
Armor kind called "utility"). The Research Attunement Devices are utilities too (owner: they stay tagged Research and
also get Utilities).

## Input

`harvest/tags/review_in/utilities.tsv` (tab-separated, UTF-8): candidate lines, columns `id`, `section`, `text`,
`utility items named (game data)` (item names on the line that the game data puts only in HUD, util, belt or NCU
slots), `weapons now` and `armor now` (the line's current Weapons/Armor tag and kind, if any). For context, all lines
are in `harvest/tags/lines.tsv` in order.

The game data tool (local; run from the repository's root folder):

    python -I tools/aodb_find.py harvest "Name"

now says `weapon` only for hand items and `utility (HUD)`, `utility (util)`, `utility (belt)`, `utility (NCU)` for the
rest; armour-tab items show as `armour/perk`. Don't use the web.

## What to write

1. **Utilities** (family `utilities`, value `Utilities`): a line about items for HUD, util, belt or NCU slots, or about
   those slots. Kinds: `HUD`, `util`, `belt` (the belt slot item, e.g. NCU belts / Belt Component Platforms), `NCU`
   (NCU memory and chips), `slots` (the slots in general), `other`. Examples: Cloaking Device, Aggression Enhancers,
   Low Light Targeting Scope, Flurry of Blows, Wen-Wen, The Repressor, Eye of the Hunter, Advanced Scent Sensor, aiming
   aids, NCU Hacker Interface, Alien Augmentation Devices, Research Attunement Devices - check each with the tool.
2. **Weapons corrections** (family `weapons`): for a line now tagged Weapons only because of a utility item, write a
   row with an empty `value` to remove the Weapons tag. Keep Weapons when the line is also about a real weapon
   (hand item) or weapon mechanics. Shields and cyberdecks are hand items: leave their tags alone.
3. **Armor corrections** (family `armor`): the armour tab has a back slot, so backpacks, cloaks, merit boards and other
   back items **are** Armor; give those lines a row with value `Armor` and kind `back`. For a line now tagged Armor only
   because of a HUD, util, belt or NCU item, write a row with an empty `value` to remove the Armor tag.

## Output

Write `harvest/tags/results/utilities_1.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

One row per decision (a line can have a utilities row and a correction row). `sure` when clear, `likely` for a
judgement, `unsure` otherwise; no tabs or line breaks in fields. Report briefly: utilities rows by kind, how many
Weapons and Armor tags you removed or re-kinded, and anything unsure. Don't touch other files; don't commit.
