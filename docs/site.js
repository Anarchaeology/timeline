// The patch notes timeline: filters, search across every note, and versions and events opened in place, all from one
// file of the notes (data/notes.json: fetched once, quietly after the page has loaded, or at the first open or search).
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const list = $('#timeline');
  const rows = [...list.children];
  const q = $('#q'), count = $('#count');
  const pick = $('#tagpick'), chips = $('#chips'), tagn = $('#tagn');
  // the eras ticked in the Filter panel's Era section, several at once (owner, 6 Dec 2026); none ticked is all
  const eraBoxes = () => [...pick.querySelectorAll('input[name=era]')];
  const era = {
    get list() { return eraBoxes().filter(c => c.checked).map(c => c.value); },
    set list(vs) { for (const c of eraBoxes()) c.checked = vs.includes(c.value); },     // (an era not offered is left out)
    label: v => { const c = eraBoxes().find(c => c.value === v); return c ? c.closest('label').textContent.trim() : v; },
  };
  let notesFile = null, index = null, lower = null, loading = null, tags = null, tagLoading = null;
  let folded = {};           // each version's lines as the search reads them: [line id, folded text]
  let onlyHits = false;      // "Matching lines only", shared by every opened version
  // the matching lines of the whole timeline, in its order, and the one stepped to (plans/reading.md, phase 3): each a
  // { v, li, id } for a line of an opened patch's notes, or { v, li, ev: true } for an event a search found
  let stops = [], at = -1;
  let failed = '';           // a data file that couldn't be fetched: 'search' (the notes) or 'tags' (shown with a retry)

  // apostrophes don't count in a search ("Smuggler's", "Smuggler’s" and "Smugglers" are one word): folded text is
  // lower case without them, and a pattern allows one between any two letters
  const APOS = /['’‘`´ʼ]/, LETTER = /[\p{L}\p{N}]/u;
  const fold = s => s.toLowerCase().replace(/['’‘`´ʼ]/g, '');
  // the notes file (plans/reading.md, phase 2: one request for all the notes, none per row): notesFile.v[version].h,
  // its notes as an opened row shows them, and .l, its text a line at a time ([line id, text]); notesFile.e[event id],
  // its note. (notesFile, not "notes", which names an opened row's notes element below: code review of #24.) The index
  // holds each version's text as written, a line of its notes on a line: folded once to search, kept as written for the
  // row's snippet. Once it is in, a search or tags waiting for it run (a load nobody waits for, the quiet one after the
  // page loads, changes nothing on the page). A failure counts only if a search or tags are waiting (their lines come
  // from this file: phase 3): it shows in the count line with a retry and stops them asking again by themselves; a
  // quiet one leaves the next search or tag to try for itself (code review of #24), and a row opening always tries (fill)
  function loadNotes() {
    if (!loading) loading = fetch('data/notes.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
      index = {}; lower = {}; folded = {};
      for (const k in j.v) {
        index[k] = j.v[k].l.map(x => x[1]).join('\n'); lower[k] = fold(index[k]);
        folded[k] = j.v[k].h ? j.v[k].l.filter(x => x[0]).map(x => [x[0], fold(x[1])]) : [];   // (only a row that opens has lines to step to)
      }
      notesFile = j;
      // a search, or tags (their count is of the file's lines: phase 3), waiting for it
      if (terms().length || lineTags().length) apply();
    }).catch(() => { loading = null; if (terms().length || lineTags().length) { failed = 'search'; apply(); } });
    return loading;
  }
  const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  // the searched terms: words, found anywhere (also inside longer words), and "quoted words", found whole and in that
  // order within one line (owner, 2 Dec 2026: respect quotes). A quotation mark not closed yet reaches to the end. A
  // word typed with an apostrophe is found only at the start of one ("can't" isn't in "significantly").
  const terms = () => q.value.split(/["“”„]/).flatMap((part, i) => i % 2 ? [{ exact: true, raw: part }]
      : part.split(/\s+/).map(raw => ({ exact: false, raw })))
    .map(t => ({ exact: t.exact, start: APOS.test(t.raw), text: fold(t.raw).trim().replace(/\s+/g, ' ') })).filter(t => t.text);
  // whether a match stands alone: no letter or digit just before or after it (apostrophes passed over)
  const letterAt = (s, i, d) => { while (s[i] && APOS.test(s[i])) i += d; return !!s[i] && LETTER.test(s[i]); };
  const whole = (s, a, b) => !letterAt(s, a - 1, -1) && !letterAt(s, b, 1);
  function has(folded, t) {
    if (!t.exact && !t.start) return folded.includes(t.text);
    for (let i = folded.indexOf(t.text); i >= 0; i = folded.indexOf(t.text, i + 1))
      if (t.exact ? whole(folded, i, i + t.text.length) : !letterAt(folded, i - 1, -1)) return true;
    return false;
  }
  // where the terms stand in a text as written: [start, end, whole word?, term's number], in order, none overlapping
  const pattern = t => new RegExp([...t.text].map(c => c === ' ' ? '\\s+' : c.replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&')).join("['’‘`´ʼ]?"), 'gi');
  function places(s, ts) {
    const all = [];
    ts.forEach((t, k) => {
      for (const m of s.matchAll(pattern(t))) {
        const b = m.index + m[0].length, w = whole(s, m.index, b);
        if (w || !t.exact && !(t.start && letterAt(s, m.index - 1, -1))) all.push([m.index, b, w, k]);
      }
    });
    all.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
    let end = 0;
    return all.filter(p => p[0] >= end && (end = p[1]));
  }
  // text with the terms marked, as HTML
  const markHtml = (s, ts) => { let out = '', last = 0;
    for (const [a, b] of places(s, ts)) { out += esc(s.slice(last, a)) + `<mark class="hit">${esc(s.slice(a, b))}</mark>`; last = b; }
    return out + esc(s.slice(last)); };

  // while searching, a row shows the words around a match instead of its first line: the place with the most of the
  // searched terms near each other, whole words before parts of words, the first such place
  const snips = new Map();
  function showSnip(li, ts) {
    const sn = li.querySelector('button.row .snip');
    if (!sn) return;
    if (!snips.has(sn)) snips.set(sn, sn.innerHTML);
    const text = ts.length && index && index[li.dataset.v];
    const ps = text ? places(text, ts) : [];
    if (!ps.length) { sn.innerHTML = snips.get(sn); return; }
    let best = ps[0], top = 0;
    ps.forEach((p, i) => {
      const near = [];
      for (let j = i; j < ps.length && ps[j][0] - p[0] < 140; j++) near[ps[j][3]] = Math.max(near[ps[j][3]] || 0, ps[j][2] ? 1.5 : 1);
      const score = near.reduce((a, b) => a + b, 0);
      if (score > top) { top = score; best = p; }
    });
    let s = Math.max(0, best[0] - 45);
    if (s > 0) { const sp = text.slice(s, best[0]).search(/\s/); if (sp >= 0) s += sp + 1; }
    const badge = sn.querySelector('.badge');
    sn.innerHTML = (badge ? badge.outerHTML + ' ' : '') + (s > 0 ? '…' : '') + markHtml(text.slice(s, best[0] + 320), ts);
  }
  // the tags of every note line (data/tags.json), fetched the first time a tag is picked
  function loadTags() {
    if (!tagLoading) tagLoading = fetch('data/tags.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(j => { tags = j.lines; apply(); }).catch(() => { tagLoading = null; failed = 'tags'; apply(); });
    return tagLoading;
  }
  const tagBoxes = () => pick.querySelectorAll('input[type=checkbox]:not([name=era])');
  const chosen = () => [...tagBoxes()].filter(c => c.checked).map(c => c.value);
  // "Events" (owner, 1 Dec 2026) is not a tag on lines but a switch for the event rows: alone it shows only the events;
  // with other tags, the versions those match plus the events (events carry no tags, so "all" can't apply to them).
  // "Patches" (owner, 2 Dec 2026), beside it, is the same for the versions: alone it shows only the versions; with
  // Events, both; with other tags it adds nothing, as those pick versions already
  // "No notes" (owner, 5 Dec 2026) likewise: alone it shows only the versions whose notes haven't been found; with
  // Events or tags, those as well
  const EV = 'events', PV = 'patches', NN = 'nonotes', SWITCH = [EV, PV, NN];
  const lineTags = () => chosen().filter(k => !SWITCH.includes(k));
  const mode = () => pick.querySelector('input[name=tagmode]:checked').value;
  // a line matches when it carries any of the chosen tags, or all of them
  const lineOk = (ts, want, m) => m === 'all' ? want.every(t => ts.includes(t)) : want.some(t => ts.includes(t));
  const versionOk = (v, want, m) => Object.values((tags && tags[v]) || {}).some(ts => lineOk(ts, want, m));

  // in an opened version, the lines the chosen tags point at
  function markLines(box, v) {
    const want = lineTags(), m = mode(), lines = (tags && tags[v]) || {};
    for (const el of box.querySelectorAll('[data-l]'))
      el.classList.toggle('tag-hit', want.length > 0 && lineOk(lines[el.dataset.l] || [], want, m));
  }

  // ...and the searched words, wherever they are in its notes
  function markWords(notes, ts) {
    for (const mk of notes.querySelectorAll('mark.hit')) mk.replaceWith(...mk.childNodes);
    notes.normalize();
    if (!ts.length) return;
    const walk = document.createTreeWalker(notes, NodeFilter.SHOW_TEXT,
      { acceptNode: n => n.parentElement.closest('.popout') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    const found = [];
    while (walk.nextNode()) { const ps = places(walk.currentNode.nodeValue, ts); if (ps.length) found.push([walk.currentNode, ps]); }
    for (const [n, ps] of found) {
      const t = n.nodeValue, frag = document.createDocumentFragment();
      let last = 0;
      for (const [a, b] of ps) {
        frag.append(t.slice(last, a));
        const mk = document.createElement('mark'); mk.className = 'hit'; mk.textContent = t.slice(a, b); frag.append(mk);
        last = b;
      }
      frag.append(t.slice(last)); n.replaceWith(frag);
    }
  }

  // The matching lines of the whole timeline, in its order (plans/reading.md, phase 3): in each patch shown, a line of
  // its notes holding any searched word or carrying the picked tags, by the line ids of the notes file, the lines an
  // opened row shows; and each event a search found. The count line counts them and the stepper stops on each, so the two
  // can't disagree (the build holds each tag's number in the Filter panel to the same lines)
  function findStops(ts, lt, m) {
    stops = []; at = -1;
    for (const x of list.querySelectorAll('.cur')) x.classList.remove('cur');
    if (!notesFile || (!ts.length && !lt.length) || (lt.length && !tags)) return;
    for (const li of rows) {
      if (li.hidden) continue;
      if (li.classList.contains('v')) {
        const v = li.dataset.v, tl = (tags && tags[v]) || {};
        for (const [id, text] of folded[v] || [])
          if ((lt.length && lineOk(tl[id] || [], lt, m)) || (ts.length && ts.some(t => has(text, t)))) stops.push({ v, li, id });
      } else if (li.classList.contains('event') && ts.length) stops.push({ v: li.id, li, ev: true });   // shown: its title matched
    }
  }
  // an opened patch's matching lines (its stops), shown with "Matching lines only"
  function refresh(box, v, ts) {
    const notes = box.querySelector('.notes');
    if (!notes) return;
    markLines(box, v); markWords(notes, ts);
    box._hits = stops.filter(s => s.v === v && !s.ev).map(s => notes.querySelector(`[data-l="${CSS.escape(s.id)}"]`)).filter(Boolean);
    showOnly(box);
  }
  function showOnly(box) {
    const notes = box.querySelector('.notes'), hits = box._hits || [], on = onlyHits && hits.length > 0;
    if (!notes) return;                        // an event's note: no lines to match
    const near = el => hits.some(h => el === h || el.contains(h) || h.contains(el));
    // a section's heading stays above its matching lines: an h4, or a line followed by a list
    const heading = el => /^H[2-4]$/.test(el.tagName) || (el.tagName === 'P' && el.nextElementSibling && el.nextElementSibling.tagName === 'UL');
    const sectionHits = el => { for (let s = el.nextElementSibling; s && !heading(s); s = s.nextElementSibling) if (near(s)) return true; return false; };
    for (const el of notes.querySelectorAll('[data-l]'))
      el.classList.toggle('nohit', on && !near(el) && !(heading(el) && sectionHits(el)) && !el.classList.contains('linked'));
    if (on) for (const d of notes.querySelectorAll('details')) if (hits.some(h => d.contains(h))) d.open = true;
  }

  // a chip for each filter in use (owner, 1 Dec 2026: an Era is easy to forget once chosen): Era first, then the
  // tags; removing a chip unticks its era or tag. (No Year filter since 4 Dec 2026, owner.)
  function showChips(want) {
    const sel = era.list;
    chips.hidden = !want.length && !sel.length;
    tagn.textContent = want.length + sel.length ? `(${want.length + sel.length})` : '';      // each era counts as one
    chips.innerHTML = sel.map(k => { const label = `Era: ${era.label(k)}`;
      return `<button type="button" class="chip" data-era="${esc(k)}" aria-label="Remove ${esc(label)}">${esc(label)} <span aria-hidden="true">×</span></button>`;
    }).join('') + want.map(k => {
      const label = [...tagBoxes()].find(c => c.value === k).dataset.label;
      return `<button type="button" class="chip${k === EV ? ' ev' : ''}" data-k="${k}" aria-label="Remove ${label}">${label} <span aria-hidden="true">×</span></button>`;
    }).join('');      // (how several tags combine is said where it is chosen, in the Filter panel: owner, 6 Dec 2026)
  }

  // --- the reader's place when a search or the filters change what is shown (owner, 12 Dec 2026) ---
  // Rows hidden or shown above the reader used to leave the page at the same number of pixels down: far along the
  // timeline a search ended at the bottom of its results, and clearing it put the reader somewhere near 2001, the
  // result they had been reading thousands of pixels away (the browser's own scroll anchoring is off: site.css). Now:
  // - a search or filter beginning shows its results from the top, and remembers where the reader was;
  // - ending (the box cleared, the last tag or era removed), it puts the reader back there, unless they have gone into
  //   the results (scrolled, stepped, opened or closed a row): then what they are reading stays where it is on screen
  //   and the rows hidden around it come back;
  // - changing meanwhile (another letter, another tag), what they are reading stays if they had gone in and it is still
  //   shown; else the new results from the top.
  // Not while the page is being put where the address or Back says (ready, below): restore places it.
  let narrow = false;        // a search, tags or an era were hiding rows when apply last ran
  let origin = null;         // the reader's place when that began
  let rest = null;           // where the page was last put at the top of the results; null: not put there by this
  let acted = false;         // the reader has stepped, or opened or closed a row, since then
  let lastRow = null, lastRowY = 0;   // ...the row they last opened, closed or clicked into, and where the page was then
  // ...or has given the page something that scrolls it (the wheel, a touch, the keys, a mouse button outside the search
  // area: the scrollbar, a middle click): the page being somewhere else counts as the reader having gone into the
  // results only after one of these. A window resized, a phone turned or its keyboard opening moves a short page of
  // results too, and the reader was then not put back where the search began (code review of #47)
  let input = false;
  // the place read before the rows went, kept while a data file they wait for is fetched: every row is hidden till it
  // comes, nothing can be held or put at the top, and the apply that follows the load settles it (code review of #47:
  // the first tag picked on a page lost an opened row, and a first search from far down ended with the masthead in view)
  let pending = null;
  const onScreen = el => !!el && el.getClientRects().length > 0;
  // what the reader is taken to be reading, the thing held still: the line stepped to, if it is in view; else the row
  // they last opened, closed or clicked into, if it is (not any open row in view: one opened long before the search,
  // its first lines showing at the foot of the window, was held and the results being read went off screen: browser
  // test. For the same reason "in view" is the upper half of the window, where a step puts its line: at the foot, the
  // rows above it are what is being read; a row clicked counts anywhere in the window until the page is scrolled: code
  // review of #47); else the first row shown that reaches below the pinned area, by more than a sliver (12 px: a row all but
  // scrolled away isn't what is being read). Only one row can stay where it is while hidden rows come back between
  // the results, and the one at the top is where a page is read from. In an opened patch that reaches up under the
  // pinned area, the line of its notes there (its lines keep their place in the page less well than its row: a search
  // marks them, and "Matching lines only" hides some)
  function placeNow() {
    const y = readAt(), inView = (el, foot) => { const r = el.getBoundingClientRect(); return r.bottom > y && r.top < foot; };
    const half = y + (innerHeight - y) / 2;
    const cur = list.querySelector('.cur');
    const stepped = cur && onScreen(cur) && inView(cur, half) ? rows.find(li => li.contains(cur)) : null;
    const li = stepped || (lastRow && !lastRow.hidden && inView(lastRow, Math.abs(scrollY - lastRowY) <= 2 ? innerHeight : half) && lastRow)
      || rows.find(li => !li.hidden && li.getBoundingClientRect().bottom > y + 12);
    if (!li) return null;
    const p = { y, li, liTop: li.getBoundingClientRect().top, el: stepped ? cur : li };
    if (!stepped && li.classList.contains('is-open') && p.liTop < y) {
      const under = y + (parseFloat(getComputedStyle(li).getPropertyValue('--rowh')) || 0);
      p.el = [...li.querySelectorAll('.notes [data-l]')].find(x => onScreen(x) && x.getBoundingClientRect().bottom > under) || li;
    }
    p.top = p.el.getBoundingClientRect().top;
    return p;
  }
  // put it back where it was in the window: the line if it is still shown, else its row; false if neither is. Two
  // things move it from there (both: code review of #47):
  // - the pinned area grown over it in the same change (the chips come with the first tag or era, the count line wraps
  //   on a phone): it goes down by as much, to be as far under that area as it was. (Not up when the area shrinks, as
  //   on a search cleared: the row stays where the eye has it, and more shows above it);
  // - a line that is gone (it no longer matches under "Matching lines only", or its patch was closed) leaves its row,
  //   whose top was far above the window while its notes were read: the row's head goes to the reading place, not back
  //   up there with unrelated rows in the window
  function hold(p) {
    const el = p && (onScreen(p.el) ? p.el : onScreen(p.li) ? p.li : null);
    if (!el) return false;
    const y = readAt();
    let to = el === p.el ? p.top : p.liTop;
    if (el !== p.el && to < p.y) to = y;
    else if (y > p.y && to < y) to += y - p.y;
    window.scrollBy({ top: el.getBoundingClientRect().top - to, behavior: 'instant' });
    return true;
  }
  // the first row just under the pinned area (a reader above that, the masthead still in view, is left there: by
  // where they were before the rows changed, sy, as a page with every row hidden while a data file is fetched is too
  // short to be anywhere but its top, and the masthead came back into view over the results)
  function toTop(sy) {
    const y = Math.max(0, list.getBoundingClientRect().top + scrollY - readAt());
    if (Math.max(scrollY, sy) > y) window.scrollTo({ top: y, behavior: 'instant' });
    rest = scrollY; acted = false; input = false; lastRow = null;
  }
  function settle(was) {
    // (a search begun and given up while its data was on the way: the rows are back, and so is the reader)
    if (!was.narrow && !narrow) { if (was.kept) hold(was.p); return; }
    if (!was.narrow) { origin = was.p; toTop(was.sy); return; }
    if (!narrow) {
      // (no results, so nothing at the reading place: back to where the search began)
      if (!hold(was.moved && was.p ? was.p : origin)) hold(origin);
      origin = null; rest = null; acted = false; input = false; lastRow = null;
      return;
    }
    if (was.moved && hold(was.p)) acted = true; else toTop(was.sy);
  }

  let searchedFor = null;      // the search box's text when apply last ran (Enter: has the search run yet?)
  function apply() {
    searchedFor = q.value;
    // where the reader is, read before the rows change
    const was = !ready ? null : pending
      || { narrow, moved: acted || rest === null || (input && Math.abs(scrollY - rest) > 2), p: placeNow(), sy: scrollY };
    const ts = terms(), marks = index ? ts : [];
    const ers = era.list, want = chosen(), m = mode();
    const lt = want.filter(k => !SWITCH.includes(k)), evOn = want.includes(EV), pvOn = want.includes(PV), nnOn = want.includes(NN);
    list.classList.toggle('ev-on', evOn);   // events show the version they came with only while Events is picked
    showChips(want);
    const inEra = li => !ers.length || ers.includes(li.dataset.era);      // eras run from one launch event to the next
    if (ts.length && !index) { if (failed !== 'search') loadNotes(); count.textContent = 'Loading the notes to search…'; }
    if (lt.length && !tags) { if (failed !== 'tags') loadTags(); count.textContent = 'Loading the tags…'; }
    // tags count and step through the notes file's lines too: asked for here, not only by a search (the quiet load may
    // have failed; code review of #25). Till it comes, the patches shown are counted
    if (lt.length && !notesFile && failed !== 'search') loadNotes();
    const match = v => !ts.length || (lower && ts.every(t => v.startsWith(t.text) || has(lower[v] || '', t)));
    const tagged = li => !want.length || (lt.length > 0 ? !!(tags && versionOk(li.dataset.v, lt, m)) : pvOn)   // Events alone: no versions
      || (nnOn && li.dataset.has === 'page');
    let shown = 0, total = 0, evShown = 0, lastYear = null, yearHas = {};
    for (const li of rows) {
      if (li.classList.contains('v')) {
        total++;
        const ok = inEra(li)
          && match(li.dataset.v) && tagged(li);
        li.hidden = !ok;
        if (ok) { shown++; yearHas[li.dataset.year] = true; showSnip(li, marks); }
      }
    }
    for (const li of rows) {
      if (li.classList.contains('event')) {
        const text = fold((li.querySelector('.title') || li).textContent);   // not its threads' titles
        // an event shows in its year; while searching, only if its own words match
        li.hidden = !inEra(li) || (want.length > 0 && !evOn)   // events carry no tags
          || (ts.length > 0 && !ts.every(t => has(text, t)));
        if (!li.hidden) { yearHas[li.dataset.year] = true; evShown++; }
      }
    }
    // a year's heading shows when anything under it does (2000 has only the beta's events)
    for (const li of rows) if (li.classList.contains('year')) li.hidden = !yearHas[li.dataset.year];
    findStops(index ? ts : [], lt, m);
    const evText = `${evShown} event${evShown === 1 ? '' : 's'}`;
    countLines = null;
    if ((failed === 'search' && (ts.length || lt.length) && !index) || (failed === 'tags' && lt.length && !tags))
      count.innerHTML = `Couldn't load the ${failed === 'tags' ? 'tags' : ts.length ? 'notes to search' : 'notes'}. <button type="button" class="retry">Try again</button>`;
    // nothing searched or filtered: no count (owner, 6 Dec 2026: "357 versions" said nothing there)
    else if (!ts.length && !want.length && !ers.length) count.textContent = '';
    // matching lines, the unit of the steps: how much there is to read, which is what the number is for (owner, 7 Dec
    // 2026: "across 109 patches" told a reader nothing they needed). An event a search found is one of them, a matching
    // line of its own (owner, 6 Dec 2026: a fine approximation); events the Events switch shows, not matched, are listed
    // after. Written by showStepper, which puts the line stepped to in front ("12 of 372 matching lines")
    else if (stops.length) countLines = { n: stops.length, after: evOn && !ts.length ? ` · ${evText}` : '' };
    // only an era, or a switch, or the tags while the notes file is still on its way: the patches shown (readers say patches)
    else if (!(ts.length && !index) && !(lt.length && !tags))
      count.textContent = evOn && !lt.length && !pvOn && !nnOn ? evText
        : (shown === total ? `${total} patches` : `${shown} of ${total} patches`) + (evOn || (ts.length && evShown) ? ` · ${evText}` : '');
    for (const li of list.querySelectorAll('.v.is-open')) { const box = li.querySelector('.open'); if (box.dataset.loaded) refresh(box, li.dataset.v, marks); }
    showStepper();
    syncUrl();
    narrow = ts.length > 0 || want.length > 0 || ers.length > 0;
    if (!was) { origin = null; rest = null; acted = false; input = false; lastRow = null; pending = null; }
    // (the rows are hidden for want of a data file, not by the search: settled by the apply its load, or a retry, brings)
    else if ((ts.length && !index) || (lt.length && !tags)) pending = { ...was, kept: true };
    else { pending = null; settle(was); }
  }
  const searched = () => index ? terms() : [];

  let timer;
  q.addEventListener('input', () => { unlink(); clearTimeout(timer); timer = setTimeout(apply, 150); });
  const qclear = $('#qclear');
  if (qclear) qclear.addEventListener('click', () => { q.value = ''; unlink(); clearTimeout(timer); apply(); q.focus(); });
  q.addEventListener('focus', loadNotes, { once: true });
  // changing what is shown leaves a linked line behind: it belonged to the view the link described
  pick.addEventListener('change', () => { unlink(); apply(); });         // the tags and the era alike
  $('#tagclear').addEventListener('click', () => { unlink(); for (const c of pick.querySelectorAll('input[type=checkbox]')) c.checked = false; apply(); });   // the eras too
  // a data file that failed to load: try again
  count.addEventListener('click', e => { if (e.target.closest('.retry')) { failed = ''; apply(); } });
  chips.addEventListener('click', e => {
    const b = e.target.closest('.chip');
    if (!b) return;
    unlink();
    if (b.dataset.era) era.list = era.list.filter(k => k !== b.dataset.era);
    else [...tagBoxes()].find(c => c.value === b.dataset.k).checked = false;
    apply();
  });
  // the panel sits in the pinned search area, so the page can't scroll to its end: it stops at the window's bottom
  // edge and scrolls inside instead
  pick.addEventListener('toggle', () => {
    const pnl = pick.querySelector('.tagpanel');
    if (!pick.open || !pnl) return;
    pnl.style.maxHeight = '';
    const r = pnl.getBoundingClientRect();
    if (r.bottom > innerHeight - 12) pnl.style.maxHeight = Math.max(180, innerHeight - r.top - 16) + 'px';
  });
  // the panel closes on a click outside it, on Escape, and when the keyboard moves on past it
  pick.addEventListener('focusout', e => { if (pick.open && e.relatedTarget && !pick.contains(e.relatedTarget)) pick.open = false; });
  document.addEventListener('click', e => { if (pick.open && !pick.contains(e.target)) pick.open = false; });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && pick.open) { pick.open = false; pick.querySelector('summary').focus(); } });

  // --- the steps through every matching line on the timeline, beside the count (plans/reading.md, phase 3) ---
  const fnav = $('#fnav'), fonly = $('#fonly');
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  // the count line while there are lines to step through, the one stepped to in front of the total: "12 of 372 matching
  // lines", one place for both numbers (owner, 6 Dec 2026: the "12 of 372" beside the steps said the total twice)
  let countLines = null;
  function showStepper() {
    if (!fnav) return;
    fnav.hidden = !stops.length;
    if (countLines) count.textContent = (at >= 0 ? `${at + 1} of ` : '') + plural(countLines.n, 'matching line', 'matching lines') + countLines.after;
    // the width of its longest form ("372 of 372 matching lines") kept from the start, so the steps after it don't move
    // as the position comes in front or gains a digit, out from under the pointer (code review of #25). The count is in
    // the mono face: a ch is a character
    // (never past its row: on a narrow phone the steps sit on a line of their own anyway, and the count wraps there
    // rather than push the page sideways. In min(), as a max-width can't cap a min-width: code review of #25)
    count.style.minWidth = countLines ? `min(${`${countLines.n} of ${plural(countLines.n, 'matching line', 'matching lines')}${countLines.after}`.length}ch, 100%)` : '';
    fonly.checked = onlyHits;
  }
  const stopEl = s => s.ev ? s.li : s.li.querySelector(`.notes [data-l="${CSS.escape(s.id)}"]`);
  // where the reading place is: just under the search area and an open row's pinned bar
  const readAt = () => (ctl ? ctl.offsetHeight : 0) + 8;
  // a stop's place on screen: its line once its patch is open, else its row
  const stopTop = s => { const el = s.li.classList.contains('is-open') && stopEl(s); return (el || s.li).getBoundingClientRect().top; };
  // The next (d = 1) or previous (-1) matching line. From the one stepped to, unless the reader has moved the page
  // themselves since (the wheel, a touch, the keys, the scrollbar) and it is out of view: then from where they are, the
  // first stop below the reading place, or the last above it; round to the other end at the last. (Asked by what the
  // reader did, not by where the line is: during a step's own smooth scroll it is out of view for a moment, and a
  // quick second step went back to the start of the screen: browser test, 6 Dec 2026)
  let wandered = true;      // the reader has moved the page themselves since the last step
  const byReader = () => { wandered = true; input = true; };
  for (const t of ['wheel', 'touchmove']) addEventListener(t, byReader, { passive: true });
  // The keys that scroll the page, each where it does (code review of #25): Page Up and Down anywhere, the search box
  // included; the arrows, Home and End except where a field takes them (the search box, a text field, a list, a radio
  // button: a button, a link or a tick box doesn't); Space except where it presses or types (a field, a button, a
  // summary, the steps' own: two quick presses of ↓ restarted the steps from the screen). A link scrolls with Space
  addEventListener('keydown', e => {
    const k = e.key, t = e.target;
    if (/^Page(Up|Down)$/.test(k)
        || (/^(Home|End|Arrow(Up|Down))$/.test(k) && !t.closest('input:not([type=checkbox]), textarea, select, [contenteditable]'))
        || (k === ' ' && !t.closest('input, textarea, select, button, summary, [contenteditable], #fnav'))) byReader();
  });
  addEventListener('mousedown', e => {
    if (e.target === document.documentElement || e.clientX >= document.documentElement.clientWidth) wandered = true;
    // (for the place kept through a search, above: the scrollbar, a middle click's own scrolling, a selection dragged)
    if (!(e.target instanceof Element) || !e.target.closest('.controls')) input = true;
  });
  let stepping = Promise.resolve();      // steps taken quickly, one after another, each from where the last one ended
  const step = d => (stepping = stepping.then(() => stepOnce(d), () => stepOnce(d)));
  async function stepOnce(d) {
    if (!stops.length) return;
    const cur = at >= 0 && stopEl(stops[at]), r = cur && cur.getBoundingClientRect();
    const inView = r && r.bottom > readAt() && r.top < innerHeight;
    let i;
    if (cur && (!wandered || inView)) i = (at + d + stops.length) % stops.length;
    else {
      const y = readAt() + (d > 0 ? 1 : -1);
      if (d > 0) { i = stops.findIndex(s => stopTop(s) >= y); if (i < 0) i = 0; }
      else { i = stops.length - 1; while (i >= 0 && stopTop(stops[i]) > y) i--; if (i < 0) i = stops.length - 1; }
    }
    await goStop(i);
  }
  // Go to stop i: its patch opened if it isn't (and the one the steps opened before, closed as they leave it: only the
  // stepper's own, never one the reader opened), the line marked (amber, its link icon on it) and put just under its
  // pinned row; the address names it, so copying the address shares that line (owner, 6 Dec 2026)
  async function goStop(i) {
    const s = stops[i], prev = at >= 0 ? stops[at] : null;
    at = i; wandered = false; acted = true;
    if (prev && prev.li !== s.li && prev.li._stepped && prev.li.classList.contains('is-open')) { await openVersion(prev.li, false, true); prev.li._stepped = false; }
    if (!s.li.classList.contains('is-open')) { await openVersion(s.li, true, true); s.li._stepped = true; }
    for (const x of list.querySelectorAll('.cur')) x.classList.remove('cur');
    const el = stopEl(s);
    if (!el) { showStepper(); return; }
    const det = el.closest('details'); if (det) det.open = true;
    el.classList.add('cur'); el.classList.remove('nohit');
    if (!s.ev) putLink(el);
    unlink(); linked = s.ev ? '' : `${s.v}/${s.id}`; here = s.v; syncUrl();
    const rowh = s.ev ? 0 : parseFloat(getComputedStyle(s.li).getPropertyValue('--rowh')) || 0;
    const dy = el.getBoundingClientRect().top - (readAt() + rowh + 4);
    window.scrollBy({ top: dy, behavior: Math.abs(dy) < innerHeight * 1.5 ? 'smooth' : 'instant' });
    showStepper();
  }
  if (fnav) {
    fnav.addEventListener('click', e => { const b = e.target.closest('.fstep'); if (b) step(+b.dataset.d); });
    // "Matching lines only", for every opened patch: the line stepped to, if it is in view (else the first matching line
    // in view: the reader may have scrolled on to another patch; code review of #25), stays where it is on screen, and
    // only what is around it changes
    fonly.addEventListener('change', () => {
      const seen = el => { const r = el.getBoundingClientRect(); return r.bottom > readAt() && r.top < innerHeight; };
      const cur = list.querySelector('.notes .cur');
      const anchor = (cur && seen(cur) && cur) || stops.map(s => !s.ev && s.li.classList.contains('is-open') && stopEl(s))
        .find(el => el && seen(el));
      const was = anchor && anchor.getBoundingClientRect().top;
      onlyHits = fonly.checked;
      for (const b of list.querySelectorAll('.open[data-loaded]')) showOnly(b);
      if (anchor) window.scrollBy({ top: anchor.getBoundingClientRect().top - was, behavior: 'instant' });
      syncUrl();
    });
  }
  // Enter in the search box steps to the next matching line, Shift+Enter the one before, as a browser's own find does
  // j and k step too, the keys shown on the buttons (owner, 6 Dec 2026), as Gmail and GitHub step: j the next, k the one
  // before. Only while there is something to step through, not while typing (the search box, a text field: the letters
  // are typed there), and not with Ctrl, Alt, Cmd or Shift held (the browser's own keys). With Caps Lock on too; and a
  // key held down steps once, not on and on after it is let go (each step waits for the last: code review of #25)
  addEventListener('keydown', e => {
    const k = e.key.toLowerCase();
    if ((k !== 'j' && k !== 'k') || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || e.isComposing || !stops.length || fnav.hidden) return;
    if (e.target.closest('input:not([type=checkbox]):not([type=radio]), textarea, select, [contenteditable]')) return;
    e.preventDefault();
    if (!e.repeat) step(k === 'j' ? 1 : -1);
  });
  // (typed faster than the search runs: it runs first, once; after that Enter goes on from the line stepped to)
  q.addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.isComposing) return;
    e.preventDefault();
    if (q.value !== searchedFor) { clearTimeout(timer); apply(); }
    step(e.shiftKey ? -1 : 1);
  });
  // the bar stays in view just under the search and filters while its version's notes scroll by
  const ctl = $('.controls');
  if (ctl && window.ResizeObserver)
    new ResizeObserver(() => document.documentElement.style.setProperty('--ctl', ctl.offsetHeight + 'px')).observe(ctl);
  if (ctl) document.documentElement.style.setProperty('--ctl', ctl.offsetHeight + 'px');   // at once too, before the first report
  // with the masthead out of sight, the pinned row shows the logo that leads to the front page (site.css)
  const masthead = $('.top');
  if (ctl && masthead) {
    const away = () => document.body.toggleAttribute('data-away', masthead.getBoundingClientRect().bottom <= 1);
    addEventListener('scroll', away, { passive: true });
    addEventListener('resize', away);
    away();
  }
  // ...and under an open row's pinned bar. site.css: --rowh, set on each open row (a patch or an event) to its own
  // height, and kept current while it is open: a long date wraps on a narrow phone, the fonts swap in, an event's title
  // runs to two lines (code review of #22: one height for the page was taken from the first open row, 0px if hidden)
  const rowSize = window.ResizeObserver && new ResizeObserver(es => {
    for (const e of es) e.target.parentElement.style.setProperty('--rowh', e.target.offsetHeight + 'px');
  });
  function rowHeight(li, open) {
    const head = li.querySelector(':scope > .head, :scope > .row');
    if (!head) return;
    if (open) li.style.setProperty('--rowh', head.offsetHeight + 'px');     // at once too, before the first report
    if (rowSize) open ? rowSize.observe(head) : rowSize.unobserve(head);
  }

  // what an opened row shows, from the notes file (no request of its own): a version's notes, straight into the changes
  // (Funcom's preamble and the sources stay on its own page, which the icon at the row's right end opens), or an
  // event's note, its words and sources under the row that already shows its date and title. If the file can't be had,
  // the row says so and offers to try again, as the search does
  async function fill(li, box, v) {
    const ev = li.classList.contains('event');
    if (!notesFile) { box.innerHTML = '<p class="loading">Opening…</p>'; await loadNotes(); }
    const h = notesFile && (ev ? notesFile.e[li.id.slice(3)] : (notesFile.v[v] || {}).h);
    if (h == null) {
      const again = notesFile ? '' : ' <button type="button" class="retry">Try again</button>';
      box.innerHTML = ev ? `<p class="loading">Couldn't open the event's note.${again} <a href="events.html#${esc(li.id.slice(3))}">The events page</a></p>`
        : `<p class="loading">Couldn't open ${esc(v)}.${again} <a href="v/${esc(v)}.html">Its own page</a></p>`;
      return;
    }
    box.innerHTML = ev ? `<div class="evnote">${h}</div>` : `<div class="notes">${h}</div>`;
    box.dataset.loaded = '1';
    if (!ev) refresh(box, v, searched());
  }
  // open a version or an event in place, from the notes file
  // quiet: reopened by the page (a link, Back, reload), not by the reader, so where the reader is stays as it was
  async function openVersion(li, open, quiet) {
    const btn = li.querySelector('button[aria-expanded]'), box = li.querySelector('.open'), v = key(li);
    if (!btn) return;                          // a version with no notes of its own has nothing to open (a link named it)
    // the row pinned at the top (site.css) while its notes scroll by: closed there, it stays where it is on screen, and
    // the rows after it come up under it, not the page jumping back to where the row began (owner, 6 Dec 2026)
    const head = li.querySelector(':scope > .head, :scope > .row');
    const was = !open && head ? head.getBoundingClientRect().top : null;
    const pinned = was !== null && li.getBoundingClientRect().top < was - 1;
    btn.setAttribute('aria-expanded', open); li.classList.toggle('is-open', open); box.hidden = !open;
    if (!quiet) li._stepped = false;         // opened or closed by the reader: theirs, never closed by the stepper
    const rl = li.querySelector('.rowlink'); if (rl) rl.tabIndex = open ? 0 : -1;
    if (!open && linked && lineVersion(linked) === v) unlink();    // closing the linked line's version
    if (!open) { li.classList.remove('linkedrow'); if (here === v) here = ''; }
    // (held still by its place in the list, not by its button: the button's bar is pinned now, and a row just under the
    // search area, held there, under-counted a linked row above it losing its label's room: code review of #22)
    else if (!quiet) goTo(v, li);
    // (a row half slid under the search area, its notes ending, comes back whole: code review of #22)
    if (pinned) window.scrollBy({ top: head.getBoundingClientRect().top - Math.max(was, ctl ? ctl.offsetHeight : 0), behavior: 'instant' });
    rowHeight(li, open);
    syncUrl();
    // reopened: its notes are kept, but the search or filters may have changed while it was closed (they refresh only
    // the open ones), so its matching lines are found again
    if (open && box.dataset.loaded && li.classList.contains('v')) refresh(box, v, searched());
    if (!open || box.dataset.loaded) return;
    await fill(li, box, v);
  }
  // the notes file couldn't be had when a row opened: try again
  list.addEventListener('click', e => {
    const b = e.target.closest('.open .retry');
    if (!b) return;
    const li = b.closest('li');
    if (failed === 'search') failed = '';
    fill(li, li.querySelector('.open'), key(li));
  });
  list.addEventListener('click', e => {
    const btn = e.target.closest('button[aria-expanded]');
    if (btn) { if (!ready) touched = true; acted = true; lastRow = btn.closest('li'); openVersion(lastRow, btn.getAttribute('aria-expanded') !== 'true'); lastRowY = scrollY; return; }
    // a click into an open version's notes (or event's note) makes it the one the reader is on (the address's #)
    const li = e.target.closest('.v.is-open, .event.is-open');
    if (li && e.target.closest('.open')) { acted = true; lastRow = li; lastRowY = scrollY; }
    if (li && e.target.closest('.open') && !e.target.closest('a') && here !== key(li)) { goTo(key(li), e.target); syncUrl(); }
  });

  // --- links: the address says what the reader is looking for and where they are, so copying it shares both ---
  // ?q=search&tags=pets,engineer&all=1&era=..&only=1 then #: the version or event the reader is on (#18.7, #ev-...), a
  // line of a version (#18.7/1/380: version/set/line), or a year a link went to (#y2004). One place, never a list
  // (owner, 6 Dec 2026): other versions left open aren't in the address; Back and Forward reopen them from the
  // page's history entry, and a reload starts over from the address alone (owner, 8 Dec 2026). An older link's
  // open=18.7,15.5 still opens those. A pixel scroll position isn't shared.
  let linked = '', anchor = '', here = '', ready = false;    // ready: the address read and its versions open, so the view may rewrite it
  const lineVersion = id => id.split('/')[0];
  // a row by its name in the address: a version by its number ("18.7"), an event by its id ("ev-...")
  const rowOf = v => v.startsWith('ev-') ? list.querySelector(`li.event#${CSS.escape(v)}`) : list.querySelector(`.v[data-v="${CSS.escape(v)}"]`);
  const key = li => li.dataset.v || li.id;
  // the reader is now on version v: the # becomes it (a line linked in another version, an event linked, let go)
  // (at: what was clicked, held still on screen though a linked row above it loses its label's room; code review of #13)
  function goTo(v, at) {
    if (!(linked && lineVersion(linked) === v) && (linked || anchor || list.querySelector('.linkedrow'))) {
      const was = at && at.getBoundingClientRect().top;
      unlink();
      for (const b of list.querySelectorAll('.open[data-loaded]')) showOnly(b);
      if (at) window.scrollBy({ top: at.getBoundingClientRect().top - was, behavior: 'instant' });
    }
    here = v;
  }
  function viewUrl() {
    const p = [], add = (k, v) => p.push(k + '=' + encodeURIComponent(v).replace(/%2C/g, ','));
    if (q.value.trim()) add('q', q.value.trim());
    const want = chosen();
    if (want.length) { add('tags', want.join(',')); if (mode() === 'all') add('all', '1'); }
    if (era.list.length) add('era', era.list.join(','));
    if (onlyHits) add('only', '1');
    // (a version with nothing to open, only a line, stays named while the reader is on it)
    const isOpen = v => { const li = rowOf(v); return !!li && (li.classList.contains('is-open') || !li.querySelector('button[aria-expanded]')); };
    if (linked && !isOpen(lineVersion(linked))) linked = '';
    if (here && !isOpen(here)) here = '';
    const shown = v => !rowOf(v).hidden;
    const h = (linked && shown(lineVersion(linked)) ? linked : '') || (here && shown(here) ? here : '') || anchor;
    return location.pathname + (p.length ? '?' + p.join('&') : '') + (h ? '#' + h : '');
  }
  function syncUrl() { if (!ready) return; try { history.replaceState(history.state, '', viewUrl()); } catch (err) {} }
  // the view a link describes, put into the search, tags, Era and the switch (an old link's year= is ignored); returns the versions to open
  function readUrl() {
    const p = new URLSearchParams(location.search);
    let h = location.hash.slice(1);
    try { h = decodeURIComponent(h); } catch (err) {}     // a stray % ("#100%") is read as it is
    q.value = p.get('q') || '';
    const want = (p.get('tags') || '').split(',').filter(Boolean);
    for (const c of tagBoxes()) c.checked = want.includes(c.value);
    pick.querySelector(`input[name=tagmode][value="${p.get('all') ? 'all' : 'any'}"]`).checked = true;
    era.list = (p.get('era') || '').split(',').filter(Boolean);       // "sl,le"; an older link's one era too
    onlyHits = p.get('only') === '1';
    unlink();
    linked = /^[\d.]+\/\d+\/\d+(\.\d+)?$/.test(h) ? h : '';     // "1/29.2": the second item shown from line 1/29
    here = linked ? lineVersion(linked) : h && rowOf(h) ? h : '';
    anchor = !here && h && document.getElementById(h) ? h : '';
    return urlOpen();
  }
  // the rows the address opens: an older link's open= list, and the version or event its # is on
  function urlOpen() {
    let h = location.hash.slice(1);
    try { h = decodeURIComponent(h); } catch (err) {}
    const open = (new URLSearchParams(location.search).get('open') || '').split(',').filter(Boolean);
    const v = /^[\d.]+\/\d+\/\d+(\.\d+)?$/.test(h) ? lineVersion(h) : h && rowOf(h) ? h : '';
    if (v && !open.includes(v)) open.push(v);
    return open;
  }
  // the linked line: scrolled to and marked (teal, labelled - the amber outline is the line stepped to), shown even
  // when Matching lines only would hide it
  function unlink() {
    linked = ''; anchor = '';
    for (const x of list.querySelectorAll('.notes .linked, .linkedrow')) x.classList.remove('linked', 'linkedrow');
  }
  // a version or event a link went to: marked as a linked line is ("Linked patch", "Linked event")
  function markRow() {
    const el = linked ? null : here ? rowOf(here) : anchor && document.getElementById(anchor);
    if (!el || !(el.matches('.v, .event'))) return null;
    el.classList.add('linkedrow');
    return el;
  }
  function lineEl(id) {
    const v = lineVersion(id), li = list.querySelector(`.v[data-v="${CSS.escape(v)}"]`);
    const l = CSS.escape(id.slice(v.length + 1));
    // a line shown joined into the one before is found by its own number too (data-also), so older links still work
    return li && (li.querySelector(`.notes [data-l="${l}"]`) || li.querySelector(`.notes [data-also~="${l}"]`));
  }
  function markLinked() {
    const el = linked && lineEl(linked);
    if (!el) return null;
    for (const x of list.querySelectorAll('.notes .linked')) x.classList.remove('linked');
    el.classList.add('linked'); el.classList.remove('nohit');
    const det = el.closest('details'); if (det) det.open = true;
    return el;
  }

  // copying a link to one line (the link icon at a line's end, on hover or tap); the whole view is shared from the
  // address bar (owner, 1 Dec 2026: no Copy link button - it confused casual readers)
  const toast = document.createElement('div');
  toast.className = 'toast'; toast.setAttribute('role', 'status'); document.body.append(toast);
  let toastTimer, copiedTimer;
  // the icon is a link to the line (owner, 3 Dec 2026), so the browser's own right-click "Copy link" and middle-click
  // "open in a new tab" work; a plain click copies it and the icon itself says so, a check and "Link copied" beside it (the
  // toast at the foot was easy to miss); the toast stays for screen readers, and shows the link when copying fails
  const LINK_SVG = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M6.5 9.5a3 3 0 0 0 4.2 0l2.3-2.3a3 3 0 0 0-4.2-4.2L7.7 4.1M9.5 6.5a3 3 0 0 0-4.2 0L3 8.8A3 3 0 0 0 7.2 13l1.1-1.1" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
  const CHECK_SVG = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const lbtn = document.createElement('a');
  lbtn.className = 'linkline'; lbtn.title = 'Copy a link to this line'; lbtn.setAttribute('aria-label', 'Copy a link to this line');
  lbtn.innerHTML = LINK_SVG;
  function unCopied() { clearTimeout(copiedTimer); lbtn.classList.remove('copied'); lbtn.innerHTML = LINK_SVG; }
  // the line alone, in its whole note (owner, 1 Dec 2026: "just a direct line link"): not this view's search or
  // filters, and the address bar goes on holding the view. By the patch's share page (s/12.6.html#1/35), which sends
  // a reader on to ./#12.6/1/35 and gives a chat app the patch's card, not the timeline's (owner, 8 Dec 2026)
  function putLink(el) {
    if (lbtn.parentElement === el) return;
    unCopied();
    lbtn.href = `s/${el.closest('li.v').dataset.v}.html#${el.dataset.l}`;
    el.append(lbtn);
  }
  list.addEventListener('mouseover', e => {
    const el = e.target.closest('.notes [data-l]');
    if (el) putLink(el);
  });
  // and gone when the pointer leaves the line, as a row's icon goes (owner, 6 Dec 2026: the last line hovered kept it
  // after the pointer left the notes); kept while it says "Link copied", on the line stepped to with the arrows, and
  // while the keyboard is on it
  // (a browser that doesn't know :focus-visible, Safari before 15.4: the icon's focus is asked instead; code review of #14)
  const keyed = a => { try { return a.matches(':focus-visible'); } catch (err) { return document.activeElement === a; } };
  function dropLink(left) {
    const el = lbtn.parentElement;
    if (!el || lbtn.classList.contains('copied') || el.classList.contains('cur') || keyed(lbtn)) return;
    if (left || !el.matches(':hover')) lbtn.remove();
  }
  lbtn.addEventListener('focusout', () => setTimeout(dropLink));   // the keyboard moving on: gone unless the pointer is on it
  list.addEventListener('mouseout', e => {
    const el = lbtn.parentElement;
    if (el && e.target.closest('.notes [data-l]') && !(e.relatedTarget && el.contains(e.relatedTarget))) dropLink(true);
  });
  // a click copies the link and the icon says so (a check, "Link copied"); a new tab or window is the browser's
  function copyLink(e, a, what, copied) {
    e.stopPropagation();
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const full = a.href;
    const done = ok => {
      clearTimeout(toastTimer);
      // emptied first and set a frame later, so the same words are read again on the next copy (code review of #19)
      const said = ok ? `Link to this ${what} copied` : 'Copy this link: ' + full;
      toast.textContent = ''; requestAnimationFrame(() => { toast.textContent = said; });
      toast.classList.toggle('on', !ok);
      if (!ok) { toastTimer = setTimeout(() => toast.classList.remove('on'), 6000); return; }
      copied();
    };
    if (navigator.clipboard) navigator.clipboard.writeText(full).then(() => done(true), () => done(false)); else done(false);
  }
  lbtn.addEventListener('click', e => { const href = lbtn.href, line = lbtn.parentElement; copyLink(e, lbtn, 'line', () => {
    if (lbtn.href !== href) return;    // moved to another line while copying: the check would mark the wrong one
    if (!lbtn.isConnected && line) line.append(lbtn);   // gone with the pointer: back, to say so
    lbtn.classList.add('copied'); lbtn.innerHTML = CHECK_SVG;
    clearTimeout(copiedTimer); copiedTimer = setTimeout(() => { unCopied(); dropLink(); }, 1800);
  }); });
  // a version's or event's own link, left of the row's icon (owner, 6 Dec 2026): the row alone ("./#14.4.2"), not
  // this view's search or filters
  list.addEventListener('click', e => {
    const a = e.target.closest('a.rowlink');
    if (!a) return;
    copyLink(e, a, a.closest('.event') ? 'event' : 'patch', () => {
      if (!a._icon) a._icon = a.innerHTML;
      a.classList.add('copied'); a.innerHTML = CHECK_SVG;
      clearTimeout(a._t); a._t = setTimeout(() => { a.classList.remove('copied'); a.innerHTML = a._icon; }, 1800);
    });
  }, true);

  readUrl();
  apply();

  // Back and Forward bring the place on the page back too (kept with this page's own history entry), when the browser
  // didn't keep the page whole; a reload starts over, as a fresh visit to the address does, with only what the address
  // names open: readers reach for it to close everything (owner, 8 Dec 2026); a shared link opens at its line, or at
  // its first opened version
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';    // the page is too short until the versions reopen
  // (also in sessionStorage: Firefox drops a history state set while leaving, and kept the one a click on a link had
  // set before, so a row closed since came back open; owner, 8 Dec 2026. So the copy in sessionStorage is this history
  // entry's own, by an id the entry gets as the page loads, when a history state is kept, and the newer of the two
  // copies is the one read. A # changed alone, a pasted link, makes a new entry: it gets its own id then, not the id of
  // the entry before it: code review of #34)
  function skey() {
    let id = history.state && history.state.entry;
    if (!id) {
      id = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
      try { history.replaceState({ ...(history.state || {}), entry: id }, ''); } catch (err) {}
    }
    return 'timeline-at:' + id;
  }
  skey();
  const UKEY = () => 'timeline-y:' + location.href;    // by address too, for a browser that loses the whole history state
  // the place, and the versions open (no longer in the address: owner, 6 Dec 2026)
  function keep() {
    const isOpen = [...list.querySelectorAll('.v.is-open, .event.is-open')];
    // (stepped: the open rows the steps opened, not the reader: the steps close them as they move on, after Back too)
    const t = { y: scrollY, open: isOpen.map(key), stepped: isOpen.filter(li => li._stepped).map(key), mark: !!list.querySelector('.linkedrow'), at: Date.now() };
    try { history.replaceState({ ...(history.state || {}), timeline: t }, ''); } catch (err) {}
    try { const j = JSON.stringify(t); sessionStorage.setItem(skey(), j); sessionStorage.setItem(UKEY(), j); } catch (err) {}
  }
  function kept() {
    const ok = t => t && t.y != null ? t : null;
    const stored = k => { try { return ok(JSON.parse(sessionStorage.getItem(k))); } catch (err) { return null; } };
    const h = ok(history.state && history.state.timeline), s = stored(skey());
    if (h && s) return (s.at || 0) >= (h.at || 0) ? s : h;
    return h || s || stored(UKEY());
  }
  // typing or choosing before the page finished loading (fonts, the logo) is the reader's, not overwritten when the
  // address is read again at pageshow (code review)
  let touched = false;
  for (const t of ['input', 'change']) document.addEventListener(t, e => { if (!ready && e.isTrusted) touched = true; }, true);
  window.addEventListener('pagehide', keep);
  document.addEventListener('click', e => { if (e.target.closest('a[href]')) keep(); }, true);    // before a link leaves
  async function restore(open, fresh) {
    ready = false;
    const nav = (performance.getEntriesByType && performance.getEntriesByType('navigation')[0] || {}).type;
    // what was kept as the page was left; its rows and place come back on Back and Forward, not on a reload, which starts
    // over (above), unless the browser reloaded a tab it had thrown away to save memory (Chrome says so): the reader
    // didn't ask for that one (code review of #34)
    const saved = !fresh && (nav === 'back_forward' || nav === 'reload') ? kept() : null;
    const k = nav === 'back_forward' || document.wasDiscarded ? saved : null;
    if (k && k.open) open = [...new Set([...open, ...k.open])];
    // what the opened versions' heights depend on, before they open
    // (the notes file for tags too: their matching lines, the count and the steps come from its lines)
    await Promise.all([(q.value.trim() || lineTags().length) && loadNotes(), lineTags().length && loadTags()].filter(Boolean));
    apply();
    for (const v of open) { const li = rowOf(v); if (li) await openVersion(li, true, true); }
    const was = linked, el = markLinked();
    if (linked && !el) linked = '';           // the line isn't there (an old link): its version is shown instead
    // a line, or an event, the address names that is a matching one too (a stepped-to line shared, or reloaded): the
    // steps go on from it
    const atStop = el ? stops.findIndex(s => !s.ev && `${s.v}/${s.id}` === linked) : stops.findIndex(s => s.ev && s.v === here);
    if (atStop >= 0) {
      at = atStop; wandered = false;
      // marked as the line stepped to (amber), not as a linked one on top of it; and its patch, opened by the steps (before
      // the reload, or for whoever the address was shared with), not the reader: the steps close it as they move on
      // (code review of #25); what was kept says which, after a reload too, though its rows don't come back (code
      // review of #34: a patch the reader had opened by hand was closed by the next step)
      const s = stops[at]; stopEl(s).classList.add('cur'); stopEl(s).classList.remove('linked');
      for (const li of rows) li._stepped = !!(saved && (saved.stepped || []).includes(key(li)));
      s.li._stepped = !(saved && (saved.open || []).includes(key(s.li)) && !(saved.stepped || []).includes(key(s.li)));
    }
    showStepper();
    // a row is marked only when the address's own # named it, not one the reader opened before the page had loaded
    // (code review of #13); nor an event that is the stop stepped to (amber, above); nor on a reload, whose # is most
    // likely the row the reader opened, not one a link went to (owner, 8 Dec 2026). A line the address names keeps its
    // "Linked line" on a reload: only a link puts a line there (the steps' own line is amber, above; code review of #34)
    let h0 = location.hash.slice(1);
    try { h0 = decodeURIComponent(h0); } catch (err) {}
    const named = !!h0 && (h0 === here || h0 === anchor) && atStop < 0;
    const row = named && (k ? k.mark : fresh || nav !== 'reload') && markRow(), toV = row ? key(row) : '';
    ready = true; syncUrl();
    const toRow = v => { const li = v && rowOf(v);
      // (room above a linked row for its label)
      if (li) window.scrollTo({ top: li.getBoundingClientRect().top + scrollY - $('.controls').offsetHeight - (li.classList.contains('linkedrow') ? 30 : 8), behavior: 'instant' }); };
    const place = () => {
      if (k) window.scrollTo({ top: k.y, behavior: 'instant' });
      else if (el) el.scrollIntoView({ block: 'center', behavior: 'instant' });
      else if (was) toRow(lineVersion(was));
      else if (toV) toRow(toV);
      else if (anchor && document.getElementById(anchor)) document.getElementById(anchor).scrollIntoView({ block: 'start', behavior: 'instant' });
      else if (open.length) toRow(open[0]);
    };
    place();
    // the pinned search area and the fonts can still change height after this, which left a linked row under the
    // search (browser test, 2 Dec 2026): back to it once they have settled, unless the reader has moved already
    let moved = false;
    const mark = () => { moved = true; };
    for (const t of ['wheel', 'touchmove', 'keydown', 'mousedown']) addEventListener(t, mark, { passive: true, once: true });
    const again = () => { if (!moved) place(); };
    requestAnimationFrame(() => requestAnimationFrame(again));
    if (document.readyState !== 'complete') addEventListener('load', again, { once: true });
    if (document.fonts) document.fonts.ready.then(again);
  }
  // a page the browser kept whole (its back-forward cache) is already as it was left; otherwise the address says
  // what to show (read again: the browser may put the form back after this script ran)
  window.addEventListener('pageshow', e => { if (!e.persisted) restore(touched ? urlOpen() : readUrl()); });
  // a link pasted over this one that differs only after the # (another line) doesn't reload the page
  window.addEventListener('hashchange', () => { skey(); restore(readUrl(), true); });     // (its new entry's id, above)
  // the notes, quietly, once the page has loaded (owner, 6 Dec 2026), unless an open or a search has asked already:
  // a row then opens, and a search answers, with nothing more to fetch
  if (document.readyState === 'complete') loadNotes(); else addEventListener('load', () => loadNotes(), { once: true });
})();
