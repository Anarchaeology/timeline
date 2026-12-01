# The Tradeskills tag (owner's ruling, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added a
**Tradeskills** tag, with this boundary:
- in: processes and recipes (anything made by combining items, in any expansion); the tradeskill skills themselves
  (Weaponsmithing, Pharma Tech, Nano Programming, Chemistry, Mechanical and Electrical Engineering, Quantum FT,
  Computer Literacy, Tutoring, Psychology) and requirements that use them; tools and benches; materials when the line is
  about using them; implant clusters and implant building;
- out: an item's stats changing when the line isn't about making it; upgrades done by handing items to an NPC; shop
  sales;
- `likely`: upgrades done by combining with a quest item.

## Input

`harvest/tags/review_in/tradeskills.tsv` (tab-separated, UTF-8): candidate lines, columns `id`, `section` (nearest
heading above), `text`. Found by a loose net: tradeskill/TS, the tradeskill skills, screwdriver, bench, cluster,
combine, blueprint, pattern, recipe, upgrade, disassemble, refine, salvage, assemble, tool, materials, gems, jewels,
crystal, kit, craft, process, ingredient, component, schematic, infuse, tinker, and any line in a section about
tradeskills or crafting. Much of it is noise: "pattern" is also pocket boss patterns (summoning, not crafting, unless
the line is about assembling the pattern); "crystal" is also nano crystals; "upgrade" is also game and client
upgrades; "tool" and "kit" are also first aid kits and UI tools; "Psychology" is also an ability-like skill used
outside tradeskills. For context, all lines are in `harvest/tags/lines.tsv` in order.

Game data tool if needed (local; run from the repository's root folder):

    python -I tools/aodb_find.py harvest "Name"

Don't use the web.

## Kinds

- `process`: a recipe or combine: new, changed, fixed, its result.
- `skill`: a tradeskill skill or a requirement using one.
- `tools`: tools, benches and the like.
- `materials`: materials and parts, when about their use in tradeskills (drops of them count if the line is about
  getting them for tradeskilling).
- `implants`: clusters, implant building, refining.
- `other`: tradeskill-related but none of these; say what.

`sure` when clear, `likely` for a judgement (and for quest-item combine upgrades), `unsure` otherwise.

## Output

Write `harvest/tags/results/tradeskills_1.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `tradeskills`, `value` = `Tradeskills`, one row per tagged line; no tabs or line breaks in fields.
Report briefly: rows by kind, how many candidates weren't tradeskills, and anything unsure. Don't touch other files;
don't commit.
