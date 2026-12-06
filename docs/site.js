// The patch notes timeline: filters, search across every note (data/search.json, fetched the first time someone
// types), and versions and events opened in place (a version's notes taken from its own page, v/<version>.html; an
// event's note from the events page, events.html).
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
  let index = null, lower = null, loading = null, tags = null, tagLoading = null;
  let onlyHits = false;      // "Matching lines only", shared by every opened version
  let failed = '';           // a data file that couldn't be fetched: 'search' or 'tags' (shown with a retry)

  // apostrophes don't count in a search ("Smuggler's", "Smuggler’s" and "Smugglers" are one word): folded text is
  // lower case without them, and a pattern allows one between any two letters
  const APOS = /['’‘`´ʼ]/, LETTER = /[\p{L}\p{N}]/u;
  const fold = s => s.toLowerCase().replace(/['’‘`´ʼ]/g, '');
  // the index holds each version's text as written, a line of its notes on a line: folded once to search, kept as
  // written for the row's snippet
  function loadIndex() {
    if (!loading) loading = fetch('data/search.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
      index = j; lower = {};
      for (const k in j) lower[k] = fold(j[k]);
      apply();
    }).catch(() => { loading = null; failed = 'search'; apply(); });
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

  // the matching lines of an opened version, in order: lines the tags point at and lines holding a searched word
  function hitLines(notes) {
    const set = new Set();
    for (const el of notes.querySelectorAll('.tag-hit, mark.hit'))
      set.add(el.classList.contains('tag-hit') ? el : el.closest('[data-l], li, p, h2, h3, h4, summary') || el);
    return [...set].sort((a, b) => a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  }

  // the bar above an opened version's notes: how many lines match, a step to each, and "Matching lines only"
  function refresh(box, v, ts) {
    const notes = box.querySelector('.notes');
    if (!notes) return;
    markLines(box, v); markWords(notes, ts);
    const hits = box._hits = hitLines(notes); box._at = -1;
    for (const el of notes.querySelectorAll('.cur')) el.classList.remove('cur');
    let bar = box.querySelector('.findbar');
    if (!bar) {
      box.insertAdjacentHTML('afterbegin', '<div class="findbar"><span class="fcount" aria-live="polite"></span>'
        + '<button type="button" class="fstep" data-d="-1" aria-label="Previous matching line">↑</button>'
        + '<button type="button" class="fstep" data-d="1" aria-label="Next matching line">↓</button>'
        + '<label><input type="checkbox" class="fonly"> Matching lines only</label></div>');
      bar = box.querySelector('.findbar');
    }
    bar.hidden = !hits.length;
    bar.querySelector('.fonly').checked = onlyHits;
    bar.querySelector('.fcount').textContent = hits.length === 1 ? '1 matching line' : `${hits.length} matching lines`;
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
  function step(box, d) {
    const hits = box._hits || [];
    if (!hits.length) return;
    if (hits[box._at]) hits[box._at].classList.remove('cur');
    box._at = box._at < 0 ? (d > 0 ? 0 : hits.length - 1) : (box._at + d + hits.length) % hits.length;
    const el = hits[box._at], det = el.closest('details');
    if (det) det.open = true;
    el.classList.add('cur');
    if (el.matches('[data-l]')) putLink(el);          // the line's link icon, within the keyboard's reach
    el.scrollIntoView({ block: 'center', behavior: 'smooth' });
    box.querySelector('.fcount').textContent = `${box._at + 1} of ${hits.length} matching lines`;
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
    }).join('') + (want.filter(k => !SWITCH.includes(k)).length > 1 ? `<span class="why">${mode() === 'all' ? 'lines match all of these' : 'lines match at least one of these'}</span>` : '');
  }

  function apply() {
    const ts = terms(), marks = index ? ts : [];
    const ers = era.list, want = chosen(), m = mode();
    const lt = want.filter(k => !SWITCH.includes(k)), evOn = want.includes(EV), pvOn = want.includes(PV), nnOn = want.includes(NN);
    list.classList.toggle('ev-on', evOn);   // events show the version they came with only while Events is picked
    showChips(want);
    const inEra = li => !ers.length || ers.includes(li.dataset.era);      // eras run from one launch event to the next
    if (ts.length && !index) { if (failed !== 'search') loadIndex(); count.textContent = 'Loading the notes to search…'; }
    if (lt.length && !tags) { if (failed !== 'tags') loadTags(); count.textContent = 'Loading the tags…'; }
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
    const evText = `${evShown} event${evShown === 1 ? '' : 's'}`;
    if ((failed === 'search' && ts.length && !index) || (failed === 'tags' && lt.length && !tags))
      count.innerHTML = `Couldn't load the ${failed === 'search' ? 'notes to search' : 'tags'}. <button type="button" class="retry">Try again</button>`;
    // nothing searched or filtered: no count (owner, 6 Dec 2026: "357 versions" said nothing there)
    else if (!ts.length && !want.length && !ers.length) count.textContent = '';
    else if (!(ts.length && !index) && !(lt.length && !tags))
      count.textContent = evOn && !lt.length && !pvOn && !nnOn ? evText
        // (readers say patches: owner, 6 Dec 2026); the events a search finds count too
        : (shown === total ? `${total} patches` : `${shown} of ${total} patches`) + (evOn || (ts.length && evShown) ? ` · ${evText}` : '');
    for (const li of list.querySelectorAll('.v.is-open')) { const box = li.querySelector('.open'); if (box.dataset.loaded) refresh(box, li.dataset.v, marks); }
    syncUrl();
  }
  const searched = () => index ? terms() : [];

  let timer;
  q.addEventListener('input', () => { unlink(); clearTimeout(timer); timer = setTimeout(apply, 150); });
  const qclear = $('#qclear');
  if (qclear) qclear.addEventListener('click', () => { q.value = ''; unlink(); clearTimeout(timer); apply(); q.focus(); });
  q.addEventListener('focus', loadIndex, { once: true });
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

  // the bar's steps and switch
  list.addEventListener('click', e => {
    const b = e.target.closest('.fstep');
    if (b) step(b.closest('.open'), +b.dataset.d);
  });
  list.addEventListener('change', e => {
    if (!e.target.classList.contains('fonly')) return;
    unlink();
    // like opening or closing a row: the switch's bar stays where it is on screen, everything above it too, and
    // only what is below it changes
    const box = e.target.closest('.open'), bar = e.target.closest('.findbar'), hits = box._hits || [];
    const barWas = bar.getBoundingClientRect().top, below = bar.getBoundingClientRect().bottom;
    // the bar pinned under the search while its version's notes scroll by: the notes above it have scrolled out
    // of sight, so the matching line just under the bar (the one stepped to, else the first in view) holds
    // still as well, as near as the bar allows
    const pinned = barWas > box.getBoundingClientRect().top + 4;
    const anchor = pinned && (box.querySelector('.notes .cur') || hits.find(h => h.getBoundingClientRect().bottom > below));
    const was = anchor && anchor.getBoundingClientRect().top;
    onlyHits = e.target.checked;
    for (const b of list.querySelectorAll('.open[data-loaded]')) { const c = b.querySelector('.fonly'); if (c) c.checked = onlyHits; showOnly(b); }
    syncUrl();
    // measured from the version's box, not the bar: a sticky bar reads wrong while its box is off screen
    const by = top => window.scrollBy({ top, behavior: 'instant' });
    const barAt = () => box.getBoundingClientRect().top + (parseFloat(getComputedStyle(box).paddingTop) || 0);
    if (anchor) {
      by(anchor.getBoundingClientRect().top - Math.min(innerHeight - 60, Math.max(below + 8, was)));
      if (barAt() > barWas) by(barAt() - barWas);    // not enough above the line to keep the bar pinned
    } else by(barAt() - barWas);
  });
  // the bar stays in view just under the search and filters while its version's notes scroll by
  const ctl = $('.controls');
  if (ctl && window.ResizeObserver)
    new ResizeObserver(() => document.documentElement.style.setProperty('--ctl', ctl.offsetHeight + 'px')).observe(ctl);
  if (ctl) document.documentElement.style.setProperty('--ctl', ctl.offsetHeight + 'px');   // at once too, before the first report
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

  // an event's note, from the events page (fetched once, the first time an event opens): its words and sources, under
  // the row that already shows its date and title. Its links are made for the events page, which sits beside this one:
  // only an in-page "#" link is sent there (here it would change the timeline's address)
  let evPage = null;
  const evDoc = () => evPage || (evPage = fetch('events.html').then(r => { if (!r.ok) throw new Error(r.status); return r.text(); })
    .then(t => new DOMParser().parseFromString(t, 'text/html')).catch(err => { evPage = null; throw err; }));
  async function openEvent(li, box) {
    const slug = li.id.slice(3);
    box.innerHTML = '<p class="loading">Opening…</p>';
    try {
      const sec = (await evDoc()).getElementById(slug);
      if (!sec) throw new Error('no note');
      const h = sec.querySelector('h2'); if (h) h.remove();
      for (const a of sec.querySelectorAll('a[href^="#"]')) a.setAttribute('href', 'events.html' + a.getAttribute('href'));
      box.innerHTML = `<div class="evnote">${sec.innerHTML}</div>`;
      box.dataset.loaded = '1';
    } catch (err) {
      box.innerHTML = `<p class="loading">Couldn't open the event's note. <a href="events.html#${esc(slug)}">The events page</a></p>`;
    }
  }
  // open a version or an event in place: a version's notes from its own page, an event's note from the events page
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
    if (li.classList.contains('event')) return openEvent(li, box);
    box.innerHTML = '<p class="loading">Opening…</p>';
    try {
      const page = new DOMParser().parseFromString(await (await fetch(`v/${encodeURIComponent(v)}.html`)).text(), 'text/html');
      const notes = page.querySelector('#notes');
      // the version page's own addresses, made for v/: a relative link or image gets "v/"; an in-page "#" link goes to
      // that page (here it would change the timeline's address); anything with a scheme or from the root stays
      // (code review, 1 Dec 2026: "//", "ftp:", "data:" and images were missed)
      for (const el of notes.querySelectorAll('[href], [src]')) {
        for (const at of ['href', 'src']) {
          const h = el.getAttribute(at);
          if (h == null) continue;
          if (h.startsWith('#')) el.setAttribute(at, `v/${encodeURIComponent(v)}.html${h}`);
          else if (!/^([a-z][a-z0-9+.-]*:|\/)/i.test(h)) el.setAttribute(at, 'v/' + h);
        }
      }
      // in the timeline, straight into the changes: Funcom's preamble (the version and date again) and the sources
      // stay on the version's own page, which the icon at the row's right end opens
      for (const el of notes.querySelectorAll('.pre, .src')) el.remove();
      box.innerHTML = `<div class="notes">${notes.innerHTML}</div>`;
      box.dataset.loaded = '1';
      refresh(box, v, searched());
    } catch (err) {
      box.innerHTML = `<p class="loading">Couldn't open ${v}. <a href="v/${v}.html">Its own page</a></p>`;
    }
  }
  list.addEventListener('click', e => {
    const btn = e.target.closest('button[aria-expanded]');
    if (btn) { if (!ready) touched = true; openVersion(btn.closest('li'), btn.getAttribute('aria-expanded') !== 'true'); return; }
    // a click into an open version's notes (or event's note) makes it the one the reader is on (the address's #)
    const li = e.target.closest('.v.is-open, .event.is-open');
    if (li && e.target.closest('.open') && !e.target.closest('a') && here !== key(li)) { goTo(key(li), e.target); syncUrl(); }
  });

  // --- links: the address says what the reader is looking for and where they are, so copying it shares both ---
  // ?q=search&tags=pets,engineer&all=1&era=..&only=1 then #: the version or event the reader is on (#18.7, #ev-...), a
  // line of a version (#18.7/1/380: version/set/line), or a year a link went to (#y2004). One place, never a list
  // (owner, 6 Dec 2026): other versions left open aren't in the address; Back and reload reopen them from the
  // page's history entry. An older link's open=18.7,15.5 still opens those. A pixel scroll position isn't shared.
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
  // filters, and the address bar goes on holding the view
  function putLink(el) {
    if (lbtn.parentElement === el) return;
    unCopied();
    lbtn.href = `${location.pathname}#${el.closest('li.v').dataset.v}/${el.dataset.l}`;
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

  // Back, Forward and reload bring the place on the page back too (kept with this page's own history entry); a
  // shared link opens at its line, or at its first opened version
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';    // the page is too short until the versions reopen
  // (also in sessionStorage, by address: a reload in some browsers drops a history state set while leaving; code review)
  const SKEY = () => 'timeline-y:' + location.href;
  // the place, and the versions open (no longer in the address: owner, 6 Dec 2026)
  function keep() {
    const t = { y: scrollY, open: [...list.querySelectorAll('.v.is-open, .event.is-open')].map(key), mark: !!list.querySelector('.linkedrow') };
    try { history.replaceState({ ...(history.state || {}), timeline: t }, ''); } catch (err) {}
    try { sessionStorage.setItem(SKEY(), JSON.stringify(t)); } catch (err) {}
  }
  function kept() {
    if (history.state && history.state.timeline && history.state.timeline.y != null) return history.state.timeline;
    try {
      const t = JSON.parse(sessionStorage.getItem(SKEY()));
      return typeof t === 'number' ? { y: t } : t && t.y != null ? t : null;     // a number: kept before 6 Dec 2026
    } catch (err) { return null; }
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
    const k = !fresh && (nav === 'back_forward' || nav === 'reload') ? kept() : null;
    if (k && k.open) open = [...new Set([...open, ...k.open])];
    // what the opened versions' heights depend on, before they open
    await Promise.all([q.value.trim() && loadIndex(), lineTags().length && loadTags()].filter(Boolean));
    apply();
    for (const v of open) { const li = rowOf(v); if (li) await openVersion(li, true, true); }
    const was = linked, el = markLinked();
    if (linked && !el) linked = '';           // the line isn't there (an old link): its version is shown instead
    // a row is marked only when the address's own # named it, not one the reader opened before the page had loaded
    // (code review of #13)
    let h0 = location.hash.slice(1);
    try { h0 = decodeURIComponent(h0); } catch (err) {}
    const named = !!h0 && (h0 === here || h0 === anchor);
    const row = (!k || k.mark) && named && markRow(), toV = row ? key(row) : '';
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
  window.addEventListener('hashchange', () => restore(readUrl(), true));
})();
