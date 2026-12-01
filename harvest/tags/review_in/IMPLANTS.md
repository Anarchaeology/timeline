# The Implants & symbiants tag (owner's rulings, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added an
**Implants & symbiants** tag, and ruled: "yes, include spirits" (the Shadowlands spirits).

## Input

`harvest/tags/review_in/implants.tsv` (tab-separated, UTF-8): candidate lines found by words (implant, symbiant,
cluster, spirit, pocket boss, Jobe, imp, ocular, treatment, disassembly, clinic), by implant or spirit names from the
game's own data, or by a section heading mentioning implants, symbiants or spirits. Columns: `id`, `section` (nearest
heading above), `text`, `game names found`. The net is loose on purpose: "Jobe" is mostly a playfield and armour,
"spirit" is also nanos and perks (Soothing Spirit, Spirit of Blessing), "treatment" is also a skill and healing,
"cluster" can be Cluster Bullets. For context, all lines are in `harvest/tags/lines.tsv` in order.

Game data tool if needed (local; run from the repository's root folder):

    python -I tools/aodb_find.py harvest "Name"

Don't use the web.

## What gets the tag

- `implant`: implants themselves (new, changed, requirements, slots, bugs), including named or special implants
  (Ethereal implants, Jobe implants, ...).
- `symbiant`: symbiants (units, slots, requirements, drops) and pocket bosses insofar as the line is about their
  symbiant drops or the bosses as symbiant sources.
- `spirit`: Shadowlands spirits (slots, requirements, drops, changes).
- `tradeskill`: making or changing implants: clusters (Shiny, Bright, Faded; Jobe clusters), implant disassembly,
  the Implant Disassembly Clinic, refined/premium implants, the implant tradeskill skills when the line is about
  implants.
- `other`: anything else implant/symbiant/spirit-related; say what.

Not this tag: nanos and perks named "spirit"; Treatment as a healing or first-aid skill when the line isn't about
implants; Cluster Bullets; Jobe as a place or armour. `sure` when clear, `likely` for a judgement, `unsure` otherwise.

## Output

Write `harvest/tags/results/implants_1.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `implants`, `value` = `Implants & symbiants`, one row per tagged line; no tabs or line breaks in
fields. Report briefly: rows by kind, how many candidates weren't about implants, and anything unsure. Don't touch
other files; don't commit.
