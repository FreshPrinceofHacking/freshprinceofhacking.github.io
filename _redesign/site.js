{
const root = document.body.dataset.root || '';
const get = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };
const put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
const de = document.documentElement;

/* theme */
const tb = document.getElementById('theme');
const mq = window.matchMedia ? matchMedia('(prefers-color-scheme: dark)') : null;
/* the reader's own choice lives in data-hh, which the viewer never touches; data-theme is the viewer's */
const cur = () => de.dataset.hh || de.dataset.theme || (mq && mq.matches ? 'dark' : 'light');
const paintTheme = () => {
  if (!tb) return;
  const t = cur();
  tb.dataset.mode = t;
  tb.setAttribute('aria-label', t === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
};
if (tb) tb.addEventListener('click', () => {
  const n = cur() === 'dark' ? 'light' : 'dark';
  de.dataset.hh = n;
  put('hh-theme', n);
  paintTheme();
});
if (mq && mq.addEventListener) mq.addEventListener('change', paintTheme);
const themeWatch = new MutationObserver(paintTheme);
themeWatch.observe(de, { attributes: true, attributeFilter: ['data-theme'] });
paintTheme();

/* read ticks */
let read = new Set(get('hh-read', []));
const paint = () => {
  document.querySelectorAll('[data-slug]').forEach(el => el.classList.toggle('is-read', read.has(el.dataset.slug)));
  document.querySelectorAll('[data-track]').forEach(el => {
    const s = el.dataset.track.split(' ');
    const n = s.filter(x => read.has(x)).length;
    el.querySelectorAll('.cnt').forEach(c => { c.textContent = n + '/' + s.length + (c.dataset.long ? ' read' : ''); });
    el.querySelectorAll('.bar i').forEach(b => { b.style.width = (100 * n / s.length) + '%'; });
    el.querySelectorAll('.blocks b').forEach((b, i) => b.classList.toggle('on', i < n));
  });
  const mb = document.getElementById('markread');
  if (mb) {
    const r = read.has(mb.dataset.s);
    mb.textContent = r ? 'Read ✓' : 'Mark as read';
    mb.setAttribute('aria-pressed', String(r));
  }
  const order = window.HH_ORDER;
  if (order) {
    const nx = order.find(p => !read.has(p[0]));
    const a = document.getElementById('nextup'), b = document.getElementById('startbtn');
    if (nx) {
      if (a) { a.href = nx[2]; a.textContent = nx[1]; }
      if (b) { b.href = nx[2]; b.textContent = read.size ? 'Continue: ' + nx[1] : 'Start reading'; }
    } else {
      if (a) { a.removeAttribute('href'); a.textContent = 'all caught up. happy hacking!'; }
      if (b) { b.href = 'tracks.html'; b.textContent = 'Review the tracks'; }
    }
  }
};
const mbtn = document.getElementById('markread');
if (mbtn) mbtn.addEventListener('click', () => {
  const s = mbtn.dataset.s;
  if (read.has(s)) read.delete(s); else read.add(s);
  put('hh-read', [...read]);
  paint();
});
window.addEventListener('storage', e => { if (e.key === 'hh-read') { read = new Set(get('hh-read', [])); paint(); } });
paint();

/* search */
const ov = document.getElementById('search');
const q = document.getElementById('q');
const res = document.getElementById('results');
let idx = null, loading = false;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const hint = t => { res.innerHTML = '<p class="hint">' + esc(t) + '</p>'; };
const run = () => {
  if (!idx) return;
  const v = q.value.trim().toLowerCase();
  if (!v) { hint('Type to search every post. Try phishing, nmap or wifi.'); return; }
  const w = v.split(/\s+/);
  const hits = idx.filter(p => w.every(x => p.l.includes(x)))
    .map(p => ({ p, s: w.filter(x => p.t.toLowerCase().includes(x)).length }))
    .sort((a, b) => b.s - a.s).slice(0, 12);
  if (!hits.length) { hint('No posts match "' + v + '".'); return; }
  const re = new RegExp('(' + w.map(rx).join('|') + ')', 'gi');
  const hl = s => esc(s).replace(re, '<mark>$1</mark>');
  res.innerHTML = hits.map(({ p }) => {
    const i = p.x.toLowerCase().indexOf(w[0]);
    const a = Math.max(0, i - 60);
    const sn = (a > 0 ? '…' : '') + p.x.slice(a, a + 170) + '…';
    return '<a class="hit" href="' + esc(root + p.u) + '"><span class="ht">' + hl(p.t) + '</span><span class="hk">' + esc(p.k) + '</span><span class="hs">' + hl(sn) + '</span></a>';
  }).join('');
};
const open = () => {
  if (!ov) return;
  ov.hidden = false;
  document.body.classList.add('lock');
  q.focus();
  if (!idx && !loading) {
    loading = true;
    hint('Loading posts…');
    fetch(root + 'search.json').then(r => { if (!r.ok) throw new Error('bad'); return r.json(); })
      .then(d => { idx = d.map(p => Object.assign(p, { l: (p.t + ' ' + p.x).toLowerCase() })); run(); })
      .catch(() => { loading = false; hint('Search could not load. Close it and try again.'); });
  } else run();
};
const close = () => { if (!ov) return; ov.hidden = true; document.body.classList.remove('lock'); };
const sb = document.getElementById('searchbtn'); if (sb) sb.addEventListener('click', open);
const sc = document.getElementById('sclose'); if (sc) sc.addEventListener('click', close);
if (ov) ov.addEventListener('click', e => { if (e.target === ov) close(); });
if (q) {
  q.addEventListener('input', run);
  q.addEventListener('keydown', e => { if (e.key === 'Enter') { const h = res.querySelector('.hit'); if (h) location.href = h.href; } });
}
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && ov && !ov.hidden) { close(); return; }
  const tag = (document.activeElement && document.activeElement.tagName) || '';
  if (e.key === '/' && ov && ov.hidden && !/INPUT|TEXTAREA|SELECT/.test(tag) && !e.metaKey && !e.ctrlKey) { e.preventDefault(); open(); }
});
}
