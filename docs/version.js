// A version's own page: a link to one line ("17.8.html#1/48", set/line) scrolls to it and marks it, as the timeline
// does, and every line has the icon that copies such a link (owner, 2 Dec 2026). Written by hand, like site.js.
// The events page loads it too, for its notes' link icons (6 Dec 2026): each block below checks that its own part of
// the page is there and does nothing otherwise, and anything added here must do the same.
(() => {
  const notes = document.getElementById('notes');
  if (!notes) return;
  function mark(scroll) {
    let h = location.hash.slice(1);
    try { h = decodeURIComponent(h); } catch (err) {}        // a stray % is read as it is
    for (const x of notes.querySelectorAll('.linked')) x.classList.remove('linked');
    if (!/^\d+\/\d+(\.\d+)?$/.test(h)) return;                // "1/29.2": the second item shown from line 1/29
    // a line shown joined into the one before is found by its own number too (data-also), so older links still work
    const el = notes.querySelector(`[data-l="${h}"]`) || notes.querySelector(`[data-also~="${h}"]`);
    if (!el) return;                                         // the line isn't there (an old link): the page's top
    const det = el.closest('details'); if (det) det.open = true;
    el.classList.add('linked');
    if (scroll) el.scrollIntoView({ block: 'center' });
  }
  // Back, Forward and reload leave the page where the reader had it (the browser puts the scroll back), as on the
  // timeline; only arriving by a link goes to the line (owner, 6 Dec 2026). A place in the page's history is stamped
  // once it has been arrived at, so coming back to it doesn't go to the line again, within the page too (from #1/110
  // to #1/173 and Back: the browser sends the same events as for following a link, so the stamp tells them apart;
  // code review of #14)
  const seen = () => !!(history.state && history.state.seen);
  const stamp = () => { try { history.replaceState({ ...(history.state || {}), seen: 1 }, ''); } catch (err) {} };
  addEventListener('hashchange', () => { mark(!seen()); stamp(); });
  const nav = (performance.getEntriesByType && performance.getEntriesByType('navigation')[0] || {}).type;
  const arrived = !seen() && nav !== 'back_forward' && nav !== 'reload';
  mark(arrived); stamp();
  // the fonts change the lines' heights as they come in: back to the line, unless the reader has moved already
  let moved = !arrived;
  for (const t of ['wheel', 'touchmove', 'keydown', 'mousedown']) addEventListener(t, () => { moved = true; }, { passive: true, once: true });
  addEventListener('load', () => { if (!moved) mark(true); });

  const toast = document.createElement('div');
  toast.className = 'toast'; toast.setAttribute('role', 'status'); document.body.append(toast);
  let timer, copiedTimer;
  // the icon is a link to the line, so right-click "Copy link" and middle-click work; a plain click copies it and the
  // icon says so (a check and "Link copied"), as on the timeline (site.js)
  const LINK_SVG = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M6.5 9.5a3 3 0 0 0 4.2 0l2.3-2.3a3 3 0 0 0-4.2-4.2L7.7 4.1M9.5 6.5a3 3 0 0 0-4.2 0L3 8.8A3 3 0 0 0 7.2 13l1.1-1.1" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
  const CHECK_SVG = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const btn = document.createElement('a');
  btn.className = 'linkline'; btn.title = 'Copy a link to this line'; btn.setAttribute('aria-label', 'Copy a link to this line');
  btn.innerHTML = LINK_SVG;
  function unCopied() { clearTimeout(copiedTimer); btn.classList.remove('copied'); btn.innerHTML = LINK_SVG; }
  notes.addEventListener('mouseover', e => {
    const el = e.target.closest('[data-l]');
    if (!el || btn.parentElement === el) return;
    unCopied();
    btn.href = location.origin + location.pathname + '#' + el.dataset.l;
    el.append(btn);
  });
  // and gone when the pointer leaves the line, as on the timeline (owner, 6 Dec 2026: the last line hovered kept it);
  // kept while it says "Link copied", and while the keyboard is on it
  // (a browser that doesn't know :focus-visible, Safari before 15.4: the icon's focus is asked instead; code review of #14)
  const keyed = a => { try { return a.matches(':focus-visible'); } catch (err) { return document.activeElement === a; } };
  function drop(left) {
    const el = btn.parentElement;
    if (!el || btn.classList.contains('copied') || keyed(btn)) return;
    if (left || !el.matches(':hover')) btn.remove();
  }
  btn.addEventListener('focusout', () => setTimeout(drop));      // the keyboard moving on: gone unless the pointer is on it
  notes.addEventListener('mouseout', e => {
    const el = btn.parentElement;
    if (el && e.target.closest('[data-l]') && !(e.relatedTarget && el.contains(e.relatedTarget))) drop(true);
  });
  btn.addEventListener('click', e => {
    e.stopPropagation();
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;     // a new tab or window: the browser's
    e.preventDefault();
    const url = btn.href, lastEl = btn.parentElement;
    const done = ok => {
      clearTimeout(timer);
      // read out; shown only on failure. Emptied first and set a frame later, so the same words are read again on the next
      // copy (a live region whose text doesn't change is not read: code review of #19)
      const said = ok ? 'Link to this line copied' : 'Copy this link: ' + url;
      toast.textContent = ''; requestAnimationFrame(() => { toast.textContent = said; });
      toast.classList.toggle('on', !ok);
      if (!ok) { timer = setTimeout(() => toast.classList.remove('on'), 6000); return; }
      if (btn.href !== url) return;      // moved to another line while copying: the check would mark the wrong one
      if (!btn.isConnected) { btn.classList.add('copied'); lastEl.append(btn); }   // gone with the pointer: back, to say so
      btn.classList.add('copied'); btn.innerHTML = CHECK_SVG;
      clearTimeout(copiedTimer); copiedTimer = setTimeout(() => { unCopied(); drop(); }, 1800);
    };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => done(true), () => done(false)); else done(false);
  });
})();

// The events page: each note's link icon, right of its date (owner, 6 Dec 2026). A real link, so right-click "Copy link"
// and a new tab work; a plain click copies it and the icon says so (a check and "Link copied"), as on the timeline
(() => {
  const links = document.querySelectorAll('a.notelink');
  if (!links.length) return;
  const CHECK_SVG = '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const toast = document.createElement('div');
  toast.className = 'toast'; toast.setAttribute('role', 'status'); document.body.append(toast);
  let timer;
  for (const a of links) a.addEventListener('click', e => {
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;     // a new tab or window: the browser's
    e.preventDefault();
    const url = a.href;
    const done = ok => {
      clearTimeout(timer);
      const said = ok ? 'Link to this note copied' : 'Copy this link: ' + url;      // read out; shown only on failure
      toast.textContent = ''; requestAnimationFrame(() => { toast.textContent = said; });   // (read again on the next copy)
      toast.classList.toggle('on', !ok);
      if (!ok) { timer = setTimeout(() => toast.classList.remove('on'), 6000); return; }
      if (!a._icon) a._icon = a.innerHTML;
      a.classList.add('copied'); a.innerHTML = CHECK_SVG;
      clearTimeout(a._t); a._t = setTimeout(() => { a.classList.remove('copied'); a.innerHTML = a._icon; }, 1800);
    };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => done(true), () => done(false)); else done(false);
  });
})();

// Once the page's own header has scrolled away, a slim bar pinned to the top keeps the version, its date and the ← →
// links in reach (owner, 5 Dec 2026: in place of the links at the foot of the page). The header itself never moves
// or changes size, so nothing on the page jumps as the bar comes and goes.
(() => {
  const bar = document.querySelector('header.bar'), nav = bar && bar.querySelector('.prevnext');
  if (!bar || !nav || !('IntersectionObserver' in window)) return;
  const prev = nav.querySelector('a[rel=prev]'), next = nav.querySelector('a[rel=next]');
  const page = bar.querySelector('.masthead .page'), date = bar.querySelector('.masthead .date');
  const day = date && date.firstChild && date.firstChild.nodeType === 3 ? date.firstChild.textContent.trim() : '';
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text) x.textContent = text; return x; };
  const side = (cls, a) => { const s = el('span', cls); if (a) { const c = a.cloneNode(true); c.removeAttribute('rel'); s.append(c); } return s; };
  const mini = el('div', 'minibar'), wrap = el('div', 'wrap'), mv = el('a', 'mv', page ? page.textContent : '');
  mv.href = '#'; mv.title = 'Back to the top';
  if (day) mv.append(el('span', 'md', ` · ${day}`));
  wrap.append(side('mp', prev), mv, side('mn', next)); mini.append(wrap);
  const show = on => { mini.classList.toggle('on', on); mini.inert = !on; on ? mini.removeAttribute('aria-hidden') : mini.setAttribute('aria-hidden', 'true'); };
  show(false);
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  mv.addEventListener('click', e => { e.preventDefault(); scrollTo({ top: 0, behavior: calm.matches ? 'auto' : 'smooth' }); });
  document.body.append(mini);
  // as soon as the header's ← → links start to go off the top (the version number above them is gone by then), not
  // only once the whole header has (owner, 5 Dec 2026: one turn of the wheel hid them before the bar came)
  // (40px, the bar's own height: it takes over as they reach it). A late callback can bring several entries: the last
  // is the current state (code review of #10)
  new IntersectionObserver(es => { const e = es[es.length - 1]; show(e.intersectionRatio < 1 && e.boundingClientRect.top < 40); },
    { threshold: [0, 1], rootMargin: '-40px 0px 0px 0px' }).observe(nav);
})();

// On a touch screen, a swipe to the left goes to the next patch and one to the right to the previous, as the ← → links
// do (owner, 8 Dec 2026: a try, on a phone, before keeping it). The notes follow the finger a little, and once the swipe
// is far enough a label says where letting go will go; let go short of that and they come back. Not from near the
// screen's edges, where the browser's own swipe goes Back and Forward; not while zoomed in, where a sideways drag moves
// the page; not with text selected; not where something can be scrolled sideways (nothing can today, but a wide image
// or a long unbroken word would make it so); and only clearly sideways, so a scroll down the notes never turns a page.
// The label shows exactly while letting go would go (code review of #35: it showed for a swipe that had drifted too
// far down, and with text selected, and then letting go did nothing).
(() => {
  const nav = document.querySelector('header.bar .prevnext'), main = document.querySelector('main');
  if (!nav || !main || !('ontouchstart' in window)) return;
  const to = { prev: nav.querySelector('a[rel=prev]'), next: nav.querySelector('a[rel=next]') };
  if (!to.prev && !to.next) return;
  const EDGE = 32, calm = matchMedia('(prefers-reduced-motion: reduce)');
  const far = () => Math.max(60, innerWidth * 0.2);
  const hint = document.createElement('div');
  hint.className = 'swipehint'; hint.setAttribute('aria-hidden', 'true'); document.body.append(hint);
  let t = null;       // the swipe under way: where it started, how far it has gone, and which way it is going
  // the notes back in place: sliding, or at once (now) as a new touch begins, so it starts from them in place
  function settle(now) {
    t = null; hint.classList.remove('on');
    if (now === true) { main.style.transition = ''; main.style.transform = ''; main.style.opacity = ''; return; }
    if (!main.style.transform) return;
    main.style.transition = 'transform 0.15s ease-out, opacity 0.15s ease-out';
    main.style.transform = ''; main.style.opacity = '';
    setTimeout(() => { if (!t) main.style.transition = ''; }, 200);
  }
  // the notes, or a box the touch began in, run wider than the screen: a sideways drag there is the reader's, to see
  // the rest. (The notes' own width, not the page's: notes left shifted to the right by a swipe just let go make the
  // page measure wider for a moment, and the next swipe was ignored; code review of #35)
  const wide = el => {
    if (main.scrollWidth > main.clientWidth + 1) return true;
    for (; el && el !== document.body; el = el.parentElement)
      if (el.scrollWidth > el.clientWidth + 1 && /auto|scroll/.test(getComputedStyle(el).overflowX)) return true;
    return false;
  };
  // where letting go would go now, or nothing: the one test both for the label and for going (however slowly). Text
  // selected during the swipe stops it too: a long press can select a word and drag on in the same touch, which
  // started with nothing selected (code review of #35)
  const target = s => { const a = s.dx < 0 ? to.next : to.prev;
    return a && s.axis === 'x' && Math.abs(s.dx) >= far() && Math.abs(s.dx) > 2 * Math.abs(s.dy) && !String(getSelection() || '') ? a : null; };
  addEventListener('touchstart', e => {
    settle(true);
    if (e.touches.length !== 1) return;
    const p = e.touches[0];
    if (p.clientX < EDGE || p.clientX > innerWidth - EDGE) return;
    if (window.visualViewport && visualViewport.scale > 1.01) return;
    if (e.target.closest('input, textarea, select, [contenteditable]')) return;
    if (String(getSelection() || '')) return;                 // text selected: a drag may be the reader's, on it
    if (wide(e.target)) return;
    t = { x: p.clientX, y: p.clientY, dx: 0, dy: 0, axis: '' };
  }, { passive: true });
  addEventListener('touchmove', e => {
    if (!t) return;
    if (e.touches.length !== 1) { settle(); return; }          // a second finger: a pinch, not a swipe
    const p = e.touches[0];
    t.dx = p.clientX - t.x; t.dy = p.clientY - t.y;
    // which way it goes is settled once it has gone 10px: down the page is a scroll, and the swipe is over
    if (!t.axis && Math.hypot(t.dx, t.dy) > 10) t.axis = Math.abs(t.dx) > 2 * Math.abs(t.dy) ? 'x' : 'y';
    if (t.axis === 'y') { settle(); return; }
    if (t.axis !== 'x') return;
    // the first or the last patch, toward the side with none: the notes stay put (back, if the finger has turned round)
    if (!(t.dx < 0 ? to.next : to.prev)) { main.style.transform = ''; main.style.opacity = ''; hint.classList.remove('on'); return; }
    if (!calm.matches) { main.style.transition = ''; main.style.transform = `translateX(${t.dx * 0.35}px)`; main.style.opacity = String(1 - Math.min(Math.abs(t.dx) / innerWidth, 0.5)); }
    const a = target(t);
    if (a) { hint.textContent = a.textContent; hint.classList.toggle('r', t.dx < 0); }
    hint.classList.toggle('on', !!a);
  }, { passive: true });
  addEventListener('touchend', () => {
    if (!t) return;
    const a = target(t);
    if (!a) { settle(); return; }
    // the label stays as the next page loads, saying where it is going; if that takes long, or is stopped, the page
    // comes back as it was (code review of #35: it stayed shifted and faded until touched)
    t = null; location.href = a.href;
    setTimeout(() => { if (!t) settle(); }, 1000);
  }, { passive: true });
  addEventListener('touchcancel', settle, { passive: true });
  addEventListener('pageshow', settle);       // back to this page from the browser's back-forward cache: as it was
})();
