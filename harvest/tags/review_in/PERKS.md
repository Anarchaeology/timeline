# The Perks tag (owner's ruling, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added a
**Perks** tag: "weapon perks don't count as weapons. they'd be tagged as Perks (along with other perks)".

## Input

`harvest/tags/review_in/perks.tsv` (tab-separated, UTF-8): candidate lines, found by the word "perk", by a perk name
from the game's own data, or by sitting in a section whose heading mentions perks. Columns: `id`, `section` (the
nearest heading above the line), `text`, `perk names found (game data)` (with who may train them), and `read as weapon
perk` (`yes` when an earlier reader called it a weapon perk). The matching is loose on purpose: "first aid" is a skill
as well as a perk line, "Taunt" a nano, "Made", "Dark" and "Escape" ordinary words. For context around a line, all lines
are in `harvest/tags/lines.tsv` in order.

The game data tool, if you need it (local, use freely; run from the repository's root folder):

    python -I tools/aodb_find.py harvest "Name"

Don't use the web.

## What gets the Perks tag

- `action`: a change to a perk action (the special moves perks give, such as Called Shot, Bring the Pain, Body
  Tackle), including weapon perks, chains of perk actions, their timers, damage, requirements or bugs.
- `line`: a change to a perk line or its passive bonuses (Rifle Mastery, Accumulator, a breed genome line), who may
  train it, what it gives.
- `system`: the perk system itself (training, perk points, resetting, perk windows and tooltips, AI/alien perks).
- `other`: anything else perk-related; say what.

Not perks: Lost Eden research (its own system; if a line is only about research, don't tag it), nanos and skills that
share a perk's name, NPC abilities. A line that mentions perks only in passing in a change about something else counts
if the perk part is a real change. `sure` when clear, `likely` when it's a judgement, `unsure` otherwise.

## Output

Write `harvest/tags/results/perks_1.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `perks`, `value` = `Perks`, one row per line you tag. Only tagged lines; no tabs or line breaks in
fields. Report briefly: how many tagged by kind, how many candidates turned out not to be perks, and anything you were
unsure how to call. Don't touch other files; don't commit.
