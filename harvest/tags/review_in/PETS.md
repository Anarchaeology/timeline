# The Pets tag (owner's rulings, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added a
**Pets** tag: "any changes to how pets work, their balance, pathing, etc". Rulings: charmed monsters count (they act
as pets for Bureaucrats and Traders); Shadowbreeds do not; cosmetic/vanity pets count, as `likely`.

## Input

`harvest/tags/review_in/pets.tsv` (tab-separated, UTF-8): candidate lines, columns `id`, `section` (nearest heading
above), `text`. Found by a loose net: pet, bot, robot, droid, trimmer, charm, summon, minion, guardian, gorilla, mech,
demon, follower, companion, leet, vanity, warp, creation, construct, anima, spirit, NCU with robots, and any line in a
section headed "Pets". Much of it is noise: "summon" is also Fixer/MP summoned weapons and armour, team summons and
pocket boss summoning; "guardian" and "spirit" are also nanos, perks and NPCs; "warp" is also teleporting. For
context, all lines are in `harvest/tags/lines.tsv` in order.

The game data tool, if a name needs checking (local; run from the repository's root folder):

    python -I tools/aodb_find.py harvest "Name"

Don't use the web.

## What gets the tag

- `system`: how pets work for everyone or across professions: pathing, commands (/pet, attack, follow, guard, heel,
  warp), pet windows and UI, pets and zoning, pets in PvP, pet aggro, pet levels and scaling.
- `pet`: a particular pet or pet line (Engineer robots, Slayerdroids and mechs; Bureaucrat droids; Meta-Physicist
  attack, healing and mezz pets; any other summoned creature that fights or follows): new, changed, balance, bugs.
- `pet buff`: nanos, perks and items that act on pets (pet heals and buffs, trimmers, NCU upgrades for robots, pet
  warps and cleanses, Ken Fi and the like).
- `charm`: charming monsters to fight for you, and charm nanos.
- `cosmetic`: social and vanity pets (`likely`).
- `other`: pet-related but none of these; say what.

Not this tag: Shadowbreeds; summoned weapons, armour or items; team summoning and teleport "warps"; spirits worn in
implant slots; NPCs named Guardian; pocket boss summoning. `sure` when clear, `likely` for a judgement, `unsure`
otherwise.

## Output

Write `harvest/tags/results/pets_1.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `pets`, `value` = `Pets`, one row per tagged line; no tabs or line breaks in fields. Report briefly:
rows by kind, how many candidates weren't about pets, and anything unsure. Don't touch other files; don't commit.
