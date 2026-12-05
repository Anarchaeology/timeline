# A guide for AI agents (and people) exploring this repository

This repository holds Anarchy Online's patch history from 2001 on: every version, its patch notes as Funcom wrote them,
how each was dated, the major events, and the tools that build the site at https://anarchaeology.github.io/timeline/.
To answer a question about the game's history, start from the data files below rather than the HTML pages.

## Start here

| File | What it is |
|---|---|
| `docs/data/notes.csv` | **Every line of every version's notes, one row each.** The easiest place to search, filter or count. |
| `harvest/notes/versions/<version>.json` | One file per version: its date and how it was worked out, its notes, and every copy found (with links). |
| `harvest/inventory/events.tsv` | The timeline's events, with research notes on where each came from. |
| `harvest/inventory/event_sources.tsv` | Each event's note as published on the events page (Markdown links). |
| `docs/copies.csv` | Every copy of the notes that was found, with its date and link. |

### `docs/data/notes.csv`

One row per line of the notes, as the version pages show them: a sentence the source broke over two lines is one row,
and items run together on one line are rows of their own. Written by `tools/build_site.py` on every build.

| Column | Meaning |
|---|---|
| `version` | the version number, as the site names it (`12.6.2`) |
| `date` | the version's date (`YYYY-MM-DD`) |
| `date_how` | how that date is known, in words ("the day Funcom put the patch on its download server"; "estimate: on or before…") |
| `part` | `notes` for the version's own notes; `later update` for changes Funcom made while it was live, without a number of their own; `repeat of X` for the part of Funcom's list that only repeats version X's notes (17.5.1) |
| `part_date` | a later update's own date |
| `set_heading` | the heading Funcom gave the notes ("Changes from 12.5-12.6") |
| `section` | the heading inside the notes that the line falls under ("Pet changes"); a heading is not a row of its own |
| `line` | the line's id within the version: set / line (`1/23`), or a part of a line (`1/29.2`); also the anchor of its link |
| `text` | the line as plain text: no list marks, bold or link markup |
| `tags` | the site's tags for the line (professions, breeds, side, topics), `; `-separated; empty if none |
| `source` | the copy the text was taken from ("Funcom's launcher", "the fan site ao.stratics.com"); the version page's Source line names the earliest copy found, which can be another |
| `source_url` | a link to that copy, usually a Wayback Machine capture |
| `url` | the line on the site (`https://anarchaeology.github.io/timeline/v/12.6.html#1/35`) |

## Things to know before drawing conclusions

- **The text is Funcom's, as saved**, typos included. Some versions' notes are combined by hand from several copies;
  `harvest/inventory/combined_notes.json` holds those, and each version page says what was combined.
- **Dates vary in certainty.** `date_how` (or `date_from` in the JSON) says how each is known. "Saved by" and "on or
  before" dates are upper bounds; `harvest/inventory/decisions.tsv` gives the reasoning for every decided date.
- **Some versions have no notes.** They are versions known to have gone live (from a patch file, an announcement, or the
  next version's notes starting "Changes from X"); `harvest/inventory/public_lines.tsv` has the line the site shows for
  each. They have no rows in `notes.csv`.
- **Test-server notes are left out**, except where they are the only record of what went live (12.5 and 12.6). Test
  builds (12.6.3, 14.0.4…) have no page of their own.
- **Tags are readings, not facts from Funcom.** They were assigned line by line and are being reviewed; a line without a
  tag isn't necessarily unrelated.

## Where everything else is

| Path | What it is |
|---|---|
| `docs/` | the built site (GitHub Pages). `index.html` the timeline; `v/<version>.html` the version pages; `events.html`; `sources.html` (how the notes were found) |
| `docs/data/` | `search.json` (each version's text as the timeline searches it), `tags.json` (tags by version and line), `forum_links.json` / `event_links.json` (threads placed on versions and events) |
| `docs/t/`, `docs/forum/` | the Timeline forum: copies of forum threads and Funcom articles the timeline links (about 2,000 pages). Page names: `F` 2004-15 forum threads, `O` 2001-03, `N` forums.funcom.com topics, `A` Funcom's articles |
| `harvest/inventory/` | the hand-kept data: `decisions.tsv` (each version's dating decision), `date_notes.tsv`, `public_lines.tsv`, `events.tsv`, `event_sources.tsv`, `event_threads.tsv` (threads linked from events), `fan_notes.json` (notes copied from fan sites' news), `combined_notes.json`, `dev_letters.tsv` (developer letters 2001-2015) |
| `harvest/notes/` | the notes as pulled from the sources: `versions/*.json`, `summary.tsv` (one line per version), `left_out.tsv` |
| `harvest/tags/results/` | the tag readings (line id, tag, confidence, reason), merged by `tools/tags_merge.py`; `line_ids.tsv` keeps a fingerprint of each line so readings follow their text |
| `harvest/launcher/` | Funcom's in-game launcher pages (51 update series), as saved |
| `harvest/ftp/` | Funcom's FTP and patch-server listings, the source of many dates |
| `tools/` | the Python that gathers, files, tags and builds; each script starts with a comment saying what it does |

**Internal working files.** `harvest/taste_*.tsv`, `harvest/*presort*.tsv`, `harvest/*_marks_*.tsv`,
`harvest/calibration_*` and `harvest/legacy_patch_threads.tsv` record how forum threads were sorted for the Timeline
forum. They are not patch history; skip them.

## Searching the repository

- Leave out `docs/t/` and `docs/forum/` unless you want the forum copies: they are most of the repository's size, and a
  broad search drowns in them.
- For the notes, search `docs/data/notes.csv` or `harvest/notes/versions/`; for a version's whole page as published,
  `docs/v/<version>.html`.

## Building

From a clone, these rebuild the timeline, the version pages and `docs/data/` (including `notes.csv`), after a change to
events, tags or the front end:

```
python -I tools/note_lines.py harvest
python -I tools/tags_merge.py harvest
python -I tools/build_site.py harvest docs
```

The full build (`python -I tools/build_all.py harvest docs`, with `--notes` after changing the notes themselves) also
needs the raw downloads (hundreds of megabytes of saved pages, not in the repository), the forum archive's repository
and Node.js, and stops with a list of what is missing; see README.md.
