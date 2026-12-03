// A version's own page: a link to one line ("17.8.html#1/48", set/line) scrolls to it and marks it, as the timeline
// does, and every line has the icon that copies such a link (owner, 2 Dec 2026). Written by hand, like site.js.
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
  addEventListener('hashchange', () => mark(true));
  mark(true);
  // the fonts change the lines' heights as they come in: back to the line, unless the reader has moved already
  let moved = false;
  for (const t of ['wheel', 'touchmove', 'keydown', 'mousedown']) addEventListener(t, () => { moved = true; }, { passive: true, once: true });
  addEventListener('load', () => { if (!moved) mark(true); });

  const toast = document.createElement('div');
  toast.className = 'toast'; toast.setAttribute('role', 'status'); document.body.append(toast);
  let timer;
  const btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'linkline'; btn.title = 'Copy a link to this line'; btn.setAttribute('aria-label', 'Copy a link to this line');
  btn.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M6.5 9.5a3 3 0 0 0 4.2 0l2.3-2.3a3 3 0 0 0-4.2-4.2L7.7 4.1M9.5 6.5a3 3 0 0 0-4.2 0L3 8.8A3 3 0 0 0 7.2 13l1.1-1.1" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
  notes.addEventListener('mouseover', e => {
    const el = e.target.closest('[data-l]');
    if (el && btn.parentElement !== el) el.append(btn);
  });
  btn.addEventListener('click', e => {
    e.stopPropagation();
    const url = new URL('#' + btn.parentElement.dataset.l, location.href).href;
    const done = ok => { toast.textContent = ok ? 'Link to this line copied' : 'Copy this link: ' + url; toast.classList.add('on');
      clearTimeout(timer); timer = setTimeout(() => toast.classList.remove('on'), ok ? 1800 : 6000); };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => done(true), () => done(false)); else done(false);
  });
})();
