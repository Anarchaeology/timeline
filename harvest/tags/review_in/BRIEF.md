# Re-reading the patch-note lines for tags (owner's rulings, 1 Dec 2026)

You are reading one part of every line of Anarchy Online's patch notes (2001–2025) for a timeline site's filter tags.
The site lets readers filter note lines by tag. Three tag families are in play:

1. **Professions** (already tagged once; you check and correct): Adventurer, Agent, Bureaucrat, Doctor, Enforcer, Engineer,
   Fixer, Keeper, Martial Artist, Meta-Physicist, Nano-Technician, Shade, Soldier, Trader. Use exactly these spellings.
2. **Breeds** (new): Atrox, Solitus, Nanomage, Opifex.
3. **Weapons** (new): one tag, "Weapons".

A line can carry any number of tags from any family.

## Your input

`harvest/tags/review_in/part_N.tsv` (tab-separated, UTF-8): `id`, `set heading`, `text`, `professions now`, `why`.
Lines are in order, so the lines above a line show its section headings (e.g. `**Profession Changes**`, `- Agent - ...`,
`Pets`, `Perks`). `professions now` and `why` are the current profession tags and the reason given for them.

## The game data tool (local, use it as much as you like)

    python -I tools/aodb_find.py harvest "Name one" "Name two"

Run from the repository's root folder. It reads the live game client's own item, nano and perk
data and says who may use a thing: `weapon: Agent`, `nano: Soldier`, `perk action, needs Rifle Mastery 10: Agent,
Soldier`, `perk line (1-10: Atrox)`, or `open` (no profession or breed requirement). It prints exact matches first, then
names containing all the words. Notes often use a shorter or older name than the game ("Caterwaul Rifle" is
"FDA Caterwaul 913"; nanos appear as "Nano Crystal (...)"), so try the distinctive words. Limits:
- It is today's data, after the 2018 rebalance and later changes. Things changed over time.
- Procs (research procs, perk procs, nano procs), pet abilities and effect nanos have no requirement of their own; their
  profession comes from what grants them. "open" on such a thing proves nothing.
- One-word names ("Rage", "Burst") match unrelated things; read what comes back critically.
- Something not found may have been removed from the game; list it (see below) instead of guessing.

Do not use the web. AOGalaxy answers some reasons already cite ("(AOGalaxy)"); treat those as checked.

## Rule zero (the owner's): the patch note comes first

If the line itself, or its heading/section, clearly ties the change to a profession (names it, including short names
like crat, doc, engi, enf, NT, MA, MP, advy, sol, fixer, keep, shade; a passing or joking mention counts), it is tagged
with that profession, whatever today's data says. The game data is only for settling what the notes do not settle.

## Professions: what to check

- **A profession word that is only part of an item's or nano's name** ("MTI 99 Agent Match Pistol", "Infused Dust
  Brigade Engineer Pistol", "OFAB Adventurer Gloves") does not by itself make the line about that profession. Tag it
  only if the thing is limited to that profession (check the tool; owner: "MTI 99 Agent Match Pistol isn't restricted
  to agents", so that line loses Agent unless something else on it says Agent).
- **A tag that rests on an inference** (the reason names a nano, perk, item, weapon, pet or special as belonging to a
  profession, or "likely"/"unsure", and neither the line's words nor its heading say the profession): check it with the
  tool. Owner's example of the trap: "Improved the Healing Staff of Alcofribas Nasier" was guessed Doctor; it is a
  Meta-Physicist-only creation weapon.
  - limited to some professions → tag all of them (a perk action: the professions that can train the level it needs;
    owner: "since it's shared by some profs, it's relevant for those profs");
  - open to everyone → no profession tag from it;
  - limited to a breed → a breed tag, not professions (Body Tackle: Atrox Primary Genome 3 → Atrox);
  - procs and the like: keep a well-sourced tag; don't drop it just because the proc shows "open".
- **An untagged line** naming something limited to professions (a nano, perk, weapon, item) gets those professions.
- Leave alone tags that rest on the line naming the profession or on its heading (apart from the item-name case above).
- Two rules are applied later by a script; don't re-argue them: a line naming Dimach gets Martial Artist (and Keeper,
  Shade from 15.0), and a "Martial Arts" line with no other profession gets Martial Artist. **But** if a line mentions
  Dimach (or Martial Arts) only as one of several weapon special attacks in a change for everyone (owner's example,
  11.3: "All skill requirements on weapons due to special attacks (like burst, full-auto and dimach)..."), write a
  professions row with an empty value and say so: that line is a general weapons change, not a profession change.

## Breeds

Tag a line that names a breed (Atrox, Solitus, Nanomage/Nano-mage, Opifex, plural or adjective; passing mentions count),
or names something limited to a breed (breed genome perks and their actions, breed-only items or nanos: check the tool).
Breed-specific stat or body changes count. Don't tag a line just because it mentions "breed" in general.

## Weapons

Tag a line that is about weapons:
- `item`: a particular weapon or weapon family (new, removed, damage, speed, requirements, procs, who can use it, how to
  get it, its looks, a bug with it). Named weapons without a weapon word count ("the Trick Poker is trickier now").
- `family`: a group of weapons (all MA weapons, OFAB weapons, creation weapons, summoned weapons, starter weapons).
- `mechanics`: how weapons work (wielding, dual-wield/multi-wield, ammunition, weapon ranges, fist damage while wielding,
  weapon-skill requirements of special attacks).
- `special attack`: a change to a weapon special attack itself (Fling Shot, Burst, Full Auto, Aimed Shot, Fast Attack,
  Sneak Attack, Brawl, Dimach) not about a particular weapon.
- `skill buff`: a nano, perk or item that buffs a weapon skill.
- `weapon perk`: a perk action that needs a weapon type equipped, changed in a way not about the weapon.
- `other`: anything else weapon-related; say what.
`item`, `family`, `mechanics`: confidence `sure` (or `likely` if unsure). `special attack`, `skill buff`, `weapon perk`,
`other`: confidence `likely`; the owner will rule on those kinds. Shields and armour are not weapons.

## Your output

Write `harvest/tags/results/review_N.tsv` (tab-separated, UTF-8, header line, one row per tag decision):

    id	family	value	confidence	kind	reason

- `family`: `professions`, `breeds` or `weapons`.
- professions: write a row **only when you change a line's professions** (add, remove or replace). `value` is the line's
  complete new set, `;`-separated, or empty to remove all. `reason` says why, citing the tool's answer when you used it
  ("Healing Staff of Alcofribas Nasier: weapon, Meta-Physicist (game data)").
- breeds: a row for every line you tag; `value` is the breed(s), `;`-separated.
- weapons: a row for every line you tag; `value` is `Weapons`; `kind` as above.
- `confidence`: `sure`, `likely` or `unsure`.
- No tabs or line breaks inside fields.

Also write `harvest/tags/results/not_found_N.tsv`: `name`, `id`, `what the line says about it` — things the tool doesn't
know that matter for a tag (the owner checks them on Auno, which has older data).

Work through every line of your part. Write the files in chunks as you go if that helps, but end with complete files.
Report briefly at the end: rows per family, notable corrections, anything you weren't sure how to apply.
