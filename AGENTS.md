# A guide for AI agents (and people) exploring this repository

This repository holds Anarchy Online's patch history from 2001 on: every version, its patch notes as Funcom wrote them,
how each was dated, the major events, and the tools that build the site at https://anarchaeology.github.io/timeline/.
To answer a question about the game's history, start from the data files below rather than the HTML pages.

## Start here

| File | What it is |
|---|---|
| `docs/data/patches.csv` | **Every patch number, one row each:** the 357 on the timeline with their dates, and the test builds and numbers that never went live. The place to list patches or find a date. |
| `docs/data/patch-notes.csv` | **Every line of every version's notes, one row each.** The place to search, filter or count changes. |
| `docs/data/events.csv` | **Every event, one row each**, with its published note in plain text (described below). |
| `harvest/inventory/events.tsv` and `event_sources.tsv` | The events as kept by hand: research notes, and each one's published note in Markdown. |
| `harvest/notes/versions/<version>.json` | One file per version: its date and how it was worked out, its notes, and every copy found (with links). |
| `docs/copies.csv` | Every copy of the notes that was found, with its date and link. |
| `docs/data/forum-threads.csv` | **Every thread and article in the Timeline forum, one row each** (described below). The place to find a thread before fetching its page. |

The same data files are published with the site, so they can be read without a clone:
`https://anarchaeology.github.io/timeline/data/patches.csv`, `…/data/patch-notes.csv`, `…/data/events.csv`, `…/copies.csv`,
`…/data/forum-threads.csv`.
The site's Sources page links the first two. For one version's notes without a clone, read its cleaned file straight
from GitHub, `https://raw.githubusercontent.com/Anarchaeology/timeline/main/harvest/notes/clean/<version>.md` (for
example `…/clean/12.6.md`): plain text, exactly what the version page shows, except that a later update's title
("Changes 28.06.02") shows as its date ("28 June 2002"); the format is described under `harvest/notes/clean/` below.

The CSV files are UTF-8, with quoted fields that hold commas and quotes; read them with a CSV parser (Python's `csv`,
pandas), not by splitting lines on commas. `patch-notes.csv` is about 2.4 MB: filter it rather than reading it whole.

### `docs/data/patches.csv` (named `versions.csv` until 6 December 2026)

| Column | Meaning |
|---|---|
| `version` | the version number (`12.6.2`) |
| `status` | `live` (a row on the timeline, with a page); `test build` (a test-server build with no page; `see` names the version covering it); `never live` (a number that was skipped or only a series name, like 13.3 or 14.2; `see` names the first live version after it) |
| `date`, `date_how` | as in `patch-notes.csv`; empty for test builds and numbers never live |
| `notes` | `yes` if notes were found for it, `no` if not (35 live versions have none of their own, though two of them, 15.0.4 and 18.8.35, have later updates) |
| `note_lines` | how many rows of its own it has in `patch-notes.csv` (part `notes` only) |
| `combined` | `yes` if its notes were put together by hand from several copies |
| `see` | for a test build or a number never live: the version whose page covers it |
| `line` | for a version without notes, a test build or a number never live: what the site says about it |
| `url` | its page on the site (for a test build or number never live, the covering version's page) |

### `docs/data/patch-notes.csv` (named `notes.csv` until 6 December 2026)

One row per line of the notes, as the version pages show them, from the cleaned notes (below). Headings are not rows
of their own but the `section` of the lines under them, and lines the pages don't show are left out. Written by
`tools/build_site.py` on every build.

| Column | Meaning |
|---|---|
| `version` | the version number, as the site names it (`12.6.2`) |
| `date` | the version's date (`YYYY-MM-DD`) |
| `date_how` | how that date is known, in words ("the day Funcom put the patch on its download server"; "estimate: on or before…") |
| `part` | `notes` for the version's own notes; `later update` for changes Funcom made while it was live, without a number of their own. Where Funcom's list for a version goes on to repeat another version's notes (17.5.1 repeats 17.5, 18.3.1 repeats 18.3, 13.0.3's Fixer section repeats 13.0's), the repeat is left out, here and on the page, which says so under the notes. 15.4's list runs on to repeat its own last 63 lines (`1/133` to `1/195`: the first is only the tail of `1/70`'s sentence, cut off mid-word, and the rest are word for word what `1/71` to `1/132` say): that second copy is left out too, without a note on the page |
| `part_date` | a later update's own date |
| `set_heading` | the heading Funcom gave the notes ("Changes from 12.5-12.6") |
| `section` | the heading inside the notes that the line falls under ("Pet changes"); a heading is not a row of its own |
| `line` | the line's id within the version: set / line (`1/23`), or a part of a line (`1/29.2`); also the anchor of its link |
| `text` | the line as plain text: no list marks, bold or link markup |
| `tags` | the site's tags for the line (professions, breeds, side, topics), `; `-separated; empty if none |
| `source` | the copy the text was taken from ("Funcom's launcher", "the fan site ao.stratics.com"); the version page's Source line names the earliest copy found, which can be another |
| `source_url` | a link to that copy, usually a Wayback Machine capture; empty for the few with no address (Funcom's Discord posts, copied by hand, and two forum posts known without one, 13.9.2's and 14.9.1's) |
| `combined` | `yes` if the version's notes were put together by hand from several copies (see below) |
| `url` | the line on the site (`https://anarchaeology.github.io/timeline/v/12.6.html#1/35`) |

### The events

`docs/data/events.csv` has one row per event on the timeline (162):

| Column | Meaning |
|---|---|
| `date` | the event's date (`YYYY-MM-DD`; for a month or year only, a day within it) |
| `date_shown` | the date as the site shows it ("by 24 September 2001", "November 2013", "2026") |
| `certainty` | how firm the date is (as in `events.tsv` below) |
| `event` | its title on the timeline |
| `version` | the version page that lists it; empty for the 8 events before 11.0 |
| `kind` | `staff` for changes in Funcom's staff |
| `note` | its note as the events page publishes it, links written out after their words ("press release (https://…)") |
| `link` | the event's main source, where it has one (as a full address); its note names it. The timeline row links the event's note on the events page (`url`) |
| `url` | its place on the events page |

The same events as kept by hand: `harvest/inventory/events.tsv` has one row per event, tab-separated:

| Column | Meaning |
|---|---|
| `date` | the event's date (`YYYY-MM-DD`; for a month or year only, a day within it) |
| `after` | the version it is placed after on the timeline; where that number has no row of its own (14.2, never live), the build places it after the nearest row before it, moving it past rows dated no later than the event. The version page that lists it is the one it ends up after (the `version` column of `events.csv` and the events page both show it) |
| `page` | the version it came with, where it did (a dungeon opening with a patch); empty for most others |
| `certainty` | how firm the date is: `firm`, `fairly firm`, `by` (known from a later report: on or before), `month`, `year`, with notes in brackets |
| `marker` | the event's name, as on the timeline: **the key that joins the files** |
| `sources` | private research notes on where it came from: not the published note, which is in `event_sources.tsv` |
| `link` | the event's main source, where it has one; its published note names it. Every event's timeline row links its note on the events page |
| `kind` | `staff` for changes in Funcom's staff; empty for the rest |

`harvest/inventory/event_sources.tsv` (`marker`, `sources`) holds each event's **published note**, as the events page
shows it, in Markdown with links (its column is also called `sources`, but this is the public text); `event_threads.tsv` lists the forum threads linked from events (column `event` is the marker).
An event's place on the events page is `events.html#<id>`, the id being its marker in lower case with every run of
other characters turned into one `-`, trimmed, and cut at 60 characters (`tools/build_site.py`, `ev_slug`).

### The Timeline forum

The Timeline forum (`docs/forum/`, thread pages in `docs/t/`) holds copies of the forum threads and Funcom articles the
timeline links: forum threads from 2001 to 2023 on one board, Funcom's letters, news and press releases from 1999 to
2014 on the other. Threads from 2001-03 are also in the forum archive (https://anarchaeology.github.io/forums/, its own
repository), with the rest of those years' forum; later threads are only here. A page named `Ol` (`Ol154`) is a thread of
the 2001 beta forum, which numbers its threads and posts on its own: the archive's `l154.html`, not its `154.html`.

`docs/data/forum-threads.csv` has one row per thread or article, oldest first, written by `tools/forum_lists.py` (in
the full build, and in the short one under "Building" below):

| Column | Meaning |
|---|---|
| `thread` | its page name (`O62121`): `O` forum threads of 2001-03 (`Ol154`: the 2001 beta forum's own numbering, the archive's `l154.html`, not thread 154), `F` 2004-17, `N` forums.funcom.com topics, `L` forum threads filed with Funcom's letters, `A` Funcom's articles and Community News |
| `url` | its first page; a thread of several pages goes on at `<thread>-2.html` and so on |
| `board` | "Patch and event threads" or "Funcom's letters and articles" |
| `title`, `by` | its title, and who started or wrote it |
| `started` | when, as the page shows it (`YYYY-MM-DD HH:MM` for forum threads, `YYYY-MM-DD` for most articles) |
| `posts` | the thread's own number of posts on Funcom's forum, where that is known; where it isn't (a thread whose last pages or later replies weren't saved), the number saved |
| `saved` | how many posts are on its pages here, the number the site's lists show (the Timeline forum's boards, the patch pages and the events page). Fewer than `posts` only where the thread's own count is known, so to find every thread saved only in part, look for a non-empty `gaps`, not `saved` < `posts` |
| `pages` | how many pages it has here |
| `patches` | the version pages that link it, `; `-separated; empty if only events do |
| `events` | the events whose notes link it (their titles, as `event` in `events.csv`), `; `-separated |
| `gaps` | the thread's own sentence on what wasn't saved, from its last page ("The last 2 pages of this thread weren't saved.", "This thread continued after 2003; its 3 later replies aren't part of this archive."); empty if nothing is known to be missing |
| `source` | where the copy came from ("Funcom's forum archive, saved by the Wayback Machine in 2025", "Funcom's forum", "Funcom's website") |
| `source_url` | a link to that copy or to Funcom's original; empty for two threads with none |

## Things to know before drawing conclusions

- **Counting changes per version: filter on `part`.** `notes` rows are the version's own; `later update` rows came
  while it was live, without a number. Funcom also sometimes listed the same change twice in one list (18.7's "Aura of
  Revival heal timings and heal amounts have been adjusted", under Keeper at 1/310 and 1/449); to count changes rather
  than lines, drop rows of a version with identical `section` and `text`. The same words under two headings are two
  changes (18.7's "Lowered skill requirements of Spec 4 nanos", for Keepers at 1/304 and for Shades at 1/403).
- **The text is Funcom's words, cleaned for reading** (`harvest/notes/clean/`, below): headings made consistent, a
  title or first line that only restates the version or date left out, a capital at the start of every line, every
  change a bullet, and 213 major typos and lost words corrected. Every word change is listed in `harvest/notes/clean/corrections.tsv`
  (version, line, before, after), and the build checks that each cleaned line has the scraped line's words apart from
  those. The scraped text is in `harvest/notes/versions/*.json`. For the versions marked `combined`, the note was put
  together by hand from several copies, with lines that only repeat others (or never went live) left out;
  `harvest/inventory/combined_notes.json` holds each, and each version page explains it under the notes, in its Source line (inside the closed
  "Source and date" fold).
- **Dates vary in certainty.** `date_how` (or `date_from` in the JSON) says how each is known. "Saved by" and "on or
  before" dates are upper bounds; `harvest/inventory/decisions.tsv` gives the reasoning for every decided date.
- **Some versions have no notes** (35): versions known to have gone live, from a patch file, an announcement, or the next
  version's notes starting "Changes from X". They have no `notes` rows in `patch-notes.csv` (two have `later update` rows);
  `patches.csv` lists them with what the site says about each.
- **Test-server notes are left out**, except where they are the only record of what went live (12.5 and 12.6). Test
  builds (12.6.3, 14.0.4…) have no page of their own; `patches.csv` lists them, with the version covering each.
- **Tags are readings, not facts from Funcom.** They were assigned line by line and are being reviewed; a line without a
  tag isn't necessarily unrelated.

## Where everything else is

| Path | What it is |
|---|---|
| `docs/` | the built site (GitHub Pages). `index.html` the timeline; `v/<version>.html` the version pages; `events.html`; `sources.html` (how the notes were found); `patches.html` (every patch with notes, its own or later updates, by its number; not the full list `data/patches.csv` gives); `llms.txt` (for AI agents: the data tables to read rather than the pages, served at `/timeline/llms.txt`) |
| `docs/data/` | besides the CSV files: `notes.json` (what the timeline opens and searches, in one file: each version's notes as an opened row shows them, `h`, and its text a line at a time with line ids, `l`; each event's note; about 1.6 MB, so read `patch-notes.csv` instead for the notes), `tags.json` (tags by version and line), `forum_links.json` / `event_links.json` (threads placed on versions and events) |
| `docs/s/` | share pages, one per patch (`12.6.html`) and event (`ev-<id>.html`): what a row's or line's link icon copies. Each carries that patch's or event's link-preview card and sends the reader on by script to its row on the timeline (`s/12.6.html#1/35` to the line; an event's `#note` to its note on the events page). Nothing to read there: the timeline and `data/` hold it all |
| `docs/t/`, `docs/forum/` | the Timeline forum: copies of forum threads and Funcom articles the timeline links (about 2,000 pages; `docs/data/forum-threads.csv` lists them, see "The Timeline forum" above). Page names: `F` 2004-17 forum threads, `O` 2001-03 (`Ol` the 2001 beta forum's), `N` forums.funcom.com topics, `L` forum threads filed with Funcom's letters, `A` Funcom's articles; the 2002-03 developer letters are `O` pages filed with Funcom's letters too |
| `harvest/inventory/` | the hand-kept data: `decisions.tsv` (each version's dating decision), `date_notes.tsv`, `public_lines.tsv` (what the site says about a version without a page of notes), `events.tsv`, `event_sources.tsv`, `event_threads.tsv`, `fan_notes.json` (notes copied from fan sites' news), `combined_notes.json`, `dev_letters.tsv` (developer letters 2001-2015) |
| `harvest/notes/` | the notes as pulled from the sources: `versions/*.json`, `summary.tsv` (one line per version number found, test builds and typos included), `left_out.tsv` |
| `harvest/notes/clean/` | **the notes as the site shows them**, one file per version: each line with its id (`1/23`; `1/12+1/13` where two scraped lines were one sentence) and its kind (`h` heading, `p` paragraph, `-` bullet, `--` one level in, `x` not shown), then its text in Markdown (`**bold**`, `[words](link)`, `\*` a star). `corrections.tsv` lists every word changed; `review.tsv` and `typos_proposed.tsv` the questions the owner decided. Written once by `tools/clean_notes.py`, then kept by hand |
| `harvest/tags/results/` | the tag readings (line id, tag, confidence, reason), merged by `tools/tags_merge.py`, which gives no tags to a line the cleaned notes mark `x` (not shown), so a tag's number in the Filter panel is what picking it shows. Two kinds of file give a line's whole set of tags (line id, tags) and are read last: `checked_*.tsv`, the lines of 11.1 to 15.4 as the owner left them after reading each one (final: nothing after changes them), and `reread_*.tsv`, the later lines read again by what his check showed, with the reason. A heading carries no tag; the lines under it carry their own. `line_ids.tsv` keeps a fingerprint of each line so readings follow their text |
| `harvest/launcher/` | Funcom's in-game launcher pages (51 update series), as saved |
| `harvest/ftp/` | Funcom's FTP and patch-server listings, the source of many dates |
| `tools/` | the Python that gathers, files, tags and builds; each script starts with a comment saying what it does |
| `plans/` | plans for work in progress, agreed with the owner and kept up to date as it goes (`reading.md`: the pinned row, one notes file, stepping through matching lines across the timeline) |

**Internal working files.** `harvest/taste_*.tsv`, `harvest/*presort*.tsv`, `harvest/*_marks_*.tsv`,
`harvest/calibration_*` and `harvest/legacy_patch_threads.tsv` record how forum threads were sorted for the Timeline
forum. They are not patch history; skip them.

## Searching the repository

- Leave out `docs/t/` and `docs/forum/` unless you want the forum copies: they are most of the repository's size, and a
  broad search drowns in them. To find a forum copy, search `docs/data/forum-threads.csv` first.
- For the notes, search `docs/data/patch-notes.csv` or `harvest/notes/versions/`; for a version's whole page as published,
  `docs/v/<version>.html`.

## Building

From a clone, these rebuild the timeline, the version pages and `docs/data/` (including its CSV files), after a change
to events, tags or the front end. The last one reads only the built site: it brings the forum's "On the timeline" bars
and `forum-threads.csv` up to date with the events' titles, so run it after renaming an event too:

```
python -I tools/note_lines.py harvest
python -I tools/tags_merge.py harvest
python -I tools/build_site.py harvest docs
python -I tools/forum_lists.py docs
```

The full build (`python -I tools/build_all.py harvest docs`, with `--notes` after changing the notes themselves) also
needs the raw downloads (hundreds of megabytes of saved pages, not in the repository), the forum archive's repository
and Node.js, and stops with a list of what is missing; see README.md.
