# Timeline: reading across patches — plan

Agreed with the owner on 6 December 2026. Phase 1 is merged and live (PR #22); phase 2 is built (PR #24, in review);
phase 3 is not started. Kept up to date as the work goes: what is decided, what each phase does, and when it counts as
done.

Wording on the site follows the owner's rule (PR #21): "patch" for a change and its notes, "version" for the game as it
stood at a point in time.

## Why

A reader who filters for a topic (Game mechanics, say) finds the patches, but still has to open, read and close each
one in turn, and once deep in a long patch's notes they lose track of which patch they are reading. Two changes fix
this:

- an open patch's row stays pinned at the top while its notes scroll by, so the reader always knows where they are;
- the "matching lines" arrows work across the whole timeline instead of inside one opened patch, so the reader can
  step from one matching line to the next, patch after patch, without opening and closing rows by hand.

Underneath, the notes move into one data file. That makes every count exact, and opening rows and stepping cost no
further requests.

## Decided

- **Count lines, one unit everywhere.** The count line, the stepper's "12 of 418" and each tag's number in the Filter
  panel count the same matching lines. (PR #20 already makes the panel's numbers agree with the filter.)
- **The stepper closes only what it opened.** Stepping into a closed patch opens it. Stepping out closes it again, but
  only if the stepper opened it; patches the reader opened stay open. When a patch above the reading place closes, the
  scroll is corrected in the same step, so the line being read doesn't move.
- **One notes file instead of a request per patch.** All the notes are about 260 KB as sent: about the size of the
  search file, and less than a third of fetching the patch pages one by one (about 830 KB, 357 requests). After it
  loads, nothing more is fetched. This matters for GitHub's rate limit.
- **The patch pages stay** as they are, for direct links and readers who want one page.
- **Only note lines count as matches.** Source lines and date lines no longer count, as they do in today's per-patch
  bar.
- **Events that a search matches are stops** for the stepper, their note opening in place.

## Settled with the owner (6 December 2026)

1. **Phone, pinned row:** number and date only. (Built as: an open row shows only its number and date on a phone; its
   first line is the notes' own first line, just below.)
2. **Units in the Filter panel:** each number in its own unit: tags count lines, Events counts events, Patches and No
   notes count patches. No line explaining the numbers (removed in PR #21): readers work it out from context.
3. **Count line:** try "418 matching lines across 109 patches"; fall back to "in" if it doesn't fit on a phone.
4. **The address while stepping:** `#` follows the line stepped to, so copying the address shares that line; no Back
   entry per step.
5. **Loading the notes file:** quietly once the page has loaded, or at the first open, search or filter, whichever comes
   first. Nothing depends on listing every interaction that needs it.
6. **A linked row, pinned:** its "Linked patch" label isn't pinned with it: not worth the height on a phone. The label
   scrolls away with the top of the patch; the row's teal outline still marks it. (Code review of PR #22.)

## Phase 1 — the pinned row (PR #22, merged)

- An open patch's or event's row stays pinned under the search area while its notes scroll; when its notes end it
  scrolls away and the next open row pins. A patch row and its two icons are one bar (`div.head`) so they pin together.
- **Closing from the pinned position** keeps the row where it is on screen; the rows after it come up under it. No jump.
  A row closed while half slid under the search area, its notes ending, comes back whole just under it.
- **Opening a row** just under the search area keeps it where it is, even when a linked row above it gives up its
  label's room.
- **Look (chosen in the preview from mock-ups):** the row stays white like the notes; a thin edge each side in the row's
  colour (teal for a patch, amber or violet for an event), a hairline and a soft shadow under it. A linked row keeps
  only its teal outline and the shadow (the edges doubled up beside the outline); the outline is drawn just inside the
  row, so it shows whole when pinned, and the label scrolls away (settled, 6).
- **Each open row's own height** (`--rowh`, set on the row and kept current as it wraps or the fonts load) places what
  sits under it: until phase 3 removes it, the per-patch "matching lines" bar; the room above a focused link; in phase
  3, the line stepped to.
- **Keyboard:** a link the keyboard moves to in the notes stops below its pinned row (`scroll-margin-top` on the links,
  buttons and summaries of open notes). Not `scroll-padding-top` on the page: the search area and the pinned row sit in
  that strip for good, so the keyboard reaching them scrolled the page up a screen or two (code review of PR #22).
- Fixed in passing: a patch reopened after the search or filters changed kept its old marks.
- Done when: a long patch (18.7) scrolls with its row pinned; closing it from deep in its notes leaves the row in place;
  Back and reload restore as before; it works on a phone and with the keyboard. (Checked in the preview, PR #22, with
  the code review's eight findings; Chromium only.)

## Phase 2 — one notes file (PR #24, in review)

- Loaded as settled (5): quietly once the page has loaded, or at the first open or search if sooner. A search typed
  before it arrives waits for it, as it waited for `search.json`.
- The build writes `data/notes.json`, read back from the finished pages (their links already made ours), so a row shows
  exactly what it showed when it fetched its page. For each version on the timeline:
  - `h`: its notes as an opened row shows them (preamble, Source and Date lines left out, as before), addresses made for
    the timeline; only for a row that opens;
  - `l`: its text a line at a time, `[line id, text]`: each line of the notes with the id of the note line it is on
    (`1/23`, the parts `1/29.2`), or `""` for a heading, a later update's date, a version's own line about itself.
- `e`: each event's note, so events stopped fetching the events page.
- Search runs on these lines in place of `search.json`, which is gone: joined, they are its text exactly. Snippets come
  from them too. Tags stay in `tags.json`, joined per line.
- Opening a row takes its notes from the file: no request. If the file fails to load, the row says so and offers to try
  again, as the search does.
- **Build check:** every line id in a patch's notes has its text in the file and the reverse, and every tagged id is a
  line, or a line joined into one (`data-also`: 13.7's 1/4, 14.7.1's 1/13, 17.8's 1/8), so counts and stops can't drift
  apart. A row that opens with no notes stops the build too.
- Size check: 1.6 MB, 345 KB as sent (the notes and their lines side by side compress well). The build stops past
  550 KB as sent (`NOTES_KB` in `build_site.py`), so the file every reader loads can't grow unnoticed.
- Done when: search, tags, eras, links, Back and reload behave as on the live site, with one request for all the notes.
  (Checked in the preview against `main`, Chromium: every row's notes and every event's note identical to what the
  pages gave; the same rows, counts and snippets for 23 searches, tag and era filters; line and event links, reload and
  Back; the file failing and coming back.)

## Phase 3 — the timeline-wide stepper

- The count line becomes "418 matching lines across 109 patches" (settled, 3), with ↑ ↓, "12 of 418" and
  "Matching lines only" on the same line. The bar inside each opened patch goes away.
- A step goes to the next matching line in timeline order: it opens that patch if closed (without moving the reader's
  place otherwise), scrolls the line to just under the pinned row (its `--rowh`, phase 1), and marks it as today's
  stepped line is marked.
- It closes what it opened as it leaves (see Decided), with the scroll corrected.
- "Matching lines only" applies to every open patch, as it already does.
- A match is a note line holding any searched word or a picked tag; a patch is shown when it matches the whole search,
  as now. Events found by a search are stops.
- The address follows the line stepped to (settled, 4).
- Done when: the stepper's total equals the number of stops it makes (checked end to end for a tag and for a search);
  stepping through every Game mechanics line works without touching a row; Back and reload keep the place; it works on
  a phone and with the keyboard.

## Alongside — pointers for AI agents (small, separate PR)

Agents mostly fetch pages without running scripts, so one asked to read the notes may fetch all 357 patch pages in a
burst and be rate-limited. `data/notes.csv` already holds every line in one file. Point to it:

- an `llms.txt` at `/timeline/` naming the data files;
- a line in the timeline footer linking the notes table.

Both are public wording: the owner sees the text first.

## Order

PR #20 (tag counts) and PR #21 ("patch" wording, `patches.csv`) are merged and live. Then phase 1 (PR #22) → phase 2 →
phase 3, each its own PR with the usual review, smoke test and merge. The agent pointers can go in at any point.
