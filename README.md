# Anarchaeology: Timeline

The history of Anarchy Online told through its patch notes and major events. Published at
https://anarchaeology.github.io/timeline/, alongside the [Anarchaeology](https://anarchaeology.github.io/) gallery and
its [forum archive](https://anarchaeology.github.io/forums/).

Every version since 2001 with the notes found for it, about 90 events, search and filters, and a forum of the threads and
Funcom articles the timeline links, shown the way Funcom's forum looked in 2005-06.

The notes are Funcom's, gathered from its websites, launcher, forums and Discord server and from fan sites, mostly from
copies the Internet Archive's [Wayback Machine](https://web.archive.org/) saved. The site's own
[How these notes were found](https://anarchaeology.github.io/timeline/sources.html) and
[Where the events come from](https://anarchaeology.github.io/timeline/events.html) pages explain how; every version page,
thread and event links what it came from.

The forum posts are their writers' own. If you wrote something here and want it taken down, please open an issue.

Not affiliated with Funcom. Anarchy Online is a trademark of Funcom.

## What's here

| Path | What it is |
|---|---|
| `docs/` | the built site, served by GitHub Pages |
| `docs/site.js`, `docs/site.css` | the timeline's hand-written front end |
| `tools/` | the Python that gathers, files, tags and builds (and `forum.css`, the forum's look) |
| `harvest/` | the hand-made data: the versions' decided dates and notes, events and their sources, tag readings, Funcom's Discord notes |

The raw downloads the tools read (hundreds of megabytes) aren't in the repository, and some tools also read the forum
archive's repository beside this one, so the site can't be rebuilt from this repository alone.

## The build

```
python -I tools/extract_notes.py harvest ../ao_forum_harvest/threads.jsonl.gz harvest/notes
python -I tools/note_lines.py harvest
python -I tools/tags_merge.py harvest
python -I tools/thread_links.py harvest docs
python -I tools/dev_letters.py harvest docs
python -I tools/build_site.py harvest docs
python -I tools/forum_lists.py docs
npx pagefind@1.3.0 --site docs --glob "t/*.html" --output-subdir forum/pagefind
```

To look at the pages on your own PC, serve this folder with any static web server:

```
python -m http.server 8142
```

then open http://localhost:8142/docs/index.html.
