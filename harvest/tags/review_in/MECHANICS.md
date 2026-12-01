# The Game mechanics tag (owner's ruling, 1 Dec 2026)

Anarchy Online's patch notes are being tagged line by line for a timeline site's filters. The owner has added a
**Game mechanics** tag for the rules the server runs on: "not item or perk-level details. more like server side
implementation level details". The owner builds a theorycrafting tool (it computes hit chance, damage, attack ratings
and the like from the game's rules), which has to know these rules and when they changed. The owner's example, from
the 18.7 rebalance: "Full Auto: If a shot is glanced, all subsequent bullets will do 50% damage."

Deciding borderline lines (owner): "if it's a mechanic we're not sure is really tag worthy, and it doesn't have
theorycrafting impact, we wouldn't bother". So: a clear general rule gets the tag; a doubtful one only if a
theorycrafter computing outcomes would need to know it.

## Input

`harvest/tags/review_in/part_N.tsv` (tab-separated, UTF-8): every line of your part, in order, columns `id`,
`set heading`, `text`, `professions now`, `why` (ignore the last two). Read every line; there is no word net for this
tag, since these rules hide in bug fixes, balance lists and long paragraphs.

## What gets the tag

A rule about how the game computes things, in general or for a whole class of things, rather than a change to one
item, nano or perk. Kinds:
- `combat`: hit, miss, evade, glance, crit and damage rules; attack rating and defence formulas and caps; damage types
  and AC; reflect, absorb, deflect; Add All Offense/Defense (AAO/AAD) rules; and anything about agg/def (the
  aggressive/defensive slider, "AGG/DEF", the Aggressiveness stat, agg/def buffs on characters or pets; owner: "anything
  related to aggdef would be interesting") - agg/def is not AAO/AAD.
- `speed`: attack, recharge, cast and nano-recharge timing, their caps and modifiers; skill lock rules.
- `nanos`: nano resist rules, nano cost and NCU rules, stacking and overwriting rules, nano lines and strains.
- `stats`: IP costs, skill and ability caps, how buffs stack, MBS, requirement rules, trickle-down, healing formulas.
- `pvp`: PvP damage rules and caps, level ranges, PvP-only rules.
- `progression`: XP and level rules, research and perk-point rules, death and recovery rules.
- `other`: a game rule that fits none of these; say what.

A line about one item, nano or perk counts only if it states or changes a general rule (e.g. "Composite Physical
Expertise now boosts Martial Arts" doesn't; "nano programs of the same strain no longer stack" does). Bug fixes count
when they say how something is meant to work. UI, graphics, sound, chat, missions, quests and content additions don't,
unless the line states a rule. `sure` when clearly a general rule with theorycrafting impact; `likely` for a judgement;
`unsure` otherwise.

## Output

Write `harvest/tags/results/mechanics_N.tsv` (tab-separated, UTF-8, header):

    id	family	value	confidence	kind	reason

with `family` = `mechanics`, `value` = `Game mechanics`. In `reason`, state the rule in a few words as the line gives
it ("Full Auto: a glanced shot halves all later bullets"), so the list reads as a record of rule changes. One row per
tagged line; no tabs or line breaks in fields. Report briefly: rows by kind, the most important rule changes you saw,
and anything you weren't sure how to call. Don't touch other files; don't commit; don't use the web.
