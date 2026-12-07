# Anarchaeology: Timeline

The history of Anarchy Online told through its patch notes and major events. Published at
https://anarchaeology.github.io/timeline/, one section of [Anarchaeology](https://anarchaeology.github.io/).

Every version since 2001 with the notes found for it, over 100 events, search and filters, and a forum of the threads and
Funcom articles the timeline links, shown the way Funcom's forum looked in 2005-06.

The notes are Funcom's, gathered from its websites, launcher, forums and Discord server and from fan sites, mostly from
copies the Internet Archive's [Wayback Machine](https://web.archive.org/) saved. The site's own
[Sources](https://anarchaeology.github.io/timeline/sources.html) and
[Events](https://anarchaeology.github.io/timeline/events.html) pages explain how; every version page,
thread and event links what it came from.

The forum posts are their writers' own. If you wrote something here and want it taken down, please open an issue.

Not affiliated with Funcom. Anarchy Online is a trademark of Funcom.

## What's here

| Path | What it is |
|---|---|
| `docs/` | the built site, served by GitHub Pages |
| `docs/data/patches.csv` | every patch number in one table: the timeline's patches with their dates, and the test builds and numbers never live |
| `docs/data/patch-notes.csv` | every line of every version's notes in one table, with dates, tags and sources (see AGENTS.md) |
| `docs/data/forum-threads.csv` | every thread and article in the Timeline forum in one table, with the patches and events that link it and the copy it was rebuilt from |
| `docs/llms.txt` | for AI agents: where the data is, the tables to read rather than the 357 patch pages (served at `/timeline/llms.txt`) |
| `docs/site.js`, `docs/version.js`, `docs/site.css` | the timeline's hand-written front end |
| `tools/` | the Python that gathers, files, tags and builds (and `forum.css`, the forum's look) |
| `harvest/` | the hand-made data: the versions' decided dates and notes, events and their sources, tag readings, Funcom's Discord notes |

The raw downloads the tools read (hundreds of megabytes) aren't in the repository. The timeline and version pages build
from the repository alone; the forum threads, articles and search also need the downloads and the forum archive's
repository (see below).

For a guide to the data, written for AI agents and useful to anyone, see [AGENTS.md](AGENTS.md).

## The build

```
python -I tools/build_all.py harvest docs            # threads, articles, timeline, forum, search index
python -I tools/build_all.py harvest docs --notes    # the notes, their line ids and tags first
```

To look at the pages on your own PC, serve this folder with any static web server:

```
python -m http.server 8142
```

then open http://localhost:8142/docs/index.html.

## Setting up on a new computer

You need Python 3.12, and for the whole build Node.js too (the build runs Pagefind 1.3.0 through npx: run
`npx pagefind@1.3.0 --version` once to fetch it).

To change events and their wording, tag rulings or the front end, a clone is enough. Rebuild the tag files once (they are made from the
tag readings and rulings in `harvest/tags/results`), then build the timeline and version pages, and bring the forum's
links to events and its thread table up to date:

```
python -I tools/note_lines.py harvest
python -I tools/tags_merge.py harvest
python -I tools/build_site.py harvest docs
python -I tools/forum_lists.py docs
```

The whole build (`tools/build_all.py`, above), and any change to the notes themselves, also needs two things git doesn't
hold:

- **The rebuild inputs zip**, `timeline-rebuild-inputs_<date>.zip`, kept off GitHub because the raw forum pages hold
  posters' e-mail addresses. It has only files git doesn't track, in their own places:
  - `anarchaeology-patch-notes/harvest/`: the saved pages the build reads (`forum`, `forum_retry`, `later`, `events`,
    `funcomforum`, `announcements`, `teal`, `avatars`, `files` with `done.tsv`, `lostnotes/sites2001`, `inventory`)
  - `ao_forum_harvest/threads.jsonl.gz`: the forum archive's build input

  Unzip it into the folder that holds this repository's folder, and the files land where the build looks for them.
  Some saved pages have long names (up to 222 characters inside the zip), so on Windows keep that folder's path short,
  like `C:\Users\<name>\source\repos`, or Windows' 260-character limit stops the unzip.
- **The forum archive**, cloned beside this repository:
  `git clone https://github.com/Anarchaeology/forums anarchaeology-forums`

If anything is missing, the build stops and lists what is missing and where it comes from.
