/* Unmapped Past: tiny helpers, no dependencies. Notebook marks stay in the visitor's own browser. */
(function () {
  var lb = document.getElementById('lightbox');
  var body = lb && lb.querySelector('.lb-body');
  var opener = null;
  function closeLb() { lb.hidden = true; body.innerHTML = ''; document.body.classList.remove('noscroll'); if (opener) opener.focus(); opener = null; }
  document.addEventListener('click', function (e) {
    var z = e.target.closest('.zoom');
    if (z && lb) {
      body.innerHTML = '';
      var clone = z.querySelector('.frame').cloneNode(true);
      clone.classList.add('big');
      body.appendChild(clone);
      var cap = z.parentElement.querySelector('figcaption');
      if (cap) { var c = document.createElement('div'); c.className = 'lb-cap'; c.innerHTML = cap.innerHTML; body.appendChild(c); }
      lb.hidden = false; lb.scrollTop = 0; document.body.classList.add('noscroll');
      opener = z; lb.querySelector('.lb-close').focus(); return;
    }
    if (e.target.classList.contains('lb-close') || e.target === lb) closeLb();
  });
  document.addEventListener('keydown', function (e) { 
    if (!lb || lb.hidden) return;
    if (e.key === 'Escape') closeLb();
    if (e.key === 'Tab') {
      var f = lb.querySelectorAll('a[href],button'), last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); f[0].focus(); }
    }
  });

  /* Slide each string label along its string until it covers no card. */
  function placeLabels() {
    document.querySelectorAll('.cork').forEach(function (cork) {
      var box = cork.getBoundingClientRect(), W = cork.offsetWidth, taken = [];
      cork.querySelectorAll('.bnode').forEach(function (n) {
        var r = n.getBoundingClientRect(); taken.push([r.left - box.left, r.top - box.top, r.right - box.left, r.bottom - box.top]);
      });
      cork.querySelectorAll('.slabel[data-c]').forEach(function (l) {
        var c = l.dataset.c.split(',').map(Number), k = W / 1000, w = l.offsetWidth / 2 + 3, h = l.offsetHeight / 2 + 2, best = null;
        for (var i = 0; i <= 40; i++) {
          var t = 0.5 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 0.022, u = 1 - t;
          var x = (u * u * c[0] + 2 * u * t * c[2] + t * t * c[4]) * k, y = (u * u * c[1] + 2 * u * t * c[3] + t * t * c[5]) * k, hit = 0;
          if (x - w < 0 || x + w > W) hit += 1e4;
          taken.forEach(function (r) {
            var ox = Math.min(x + w, r[2]) - Math.max(x - w, r[0]), oy = Math.min(y + h, r[3]) - Math.max(y - h, r[1]);
            if (ox > 0 && oy > 0) hit += ox * oy;
          });
          if (!best || hit < best[0]) best = [hit, x, y];
          if (!hit) break;
        }
        l.style.left = best[1] + 'px'; l.style.top = best[2] + 'px';
        l.style.visibility = best[0] > w * h * 1.2 ? 'hidden' : '';
        taken.push([best[1] - w, best[2] - h, best[1] + w, best[2] + h]);
      });
    });
  }
  placeLabels();
  window.addEventListener('load', placeLabels);
  window.addEventListener('resize', placeLabels);

  var MARKS = ['', 'maybe', 'no', 'yes'];
  var store = {};
  try { store = JSON.parse(localStorage.getItem('unmapped-notebook') || '{}'); } catch (e) { store = {}; }
  function apply(li) {
    var m = store[li.dataset.key] || '';
    MARKS.forEach(function (k) { if (k) li.classList.remove('mark-' + k); });
    if (m) li.classList.add('mark-' + m);
    li.querySelector('.tk').textContent = { maybe: '?', no: '\u2717', yes: '\u2713' }[m] || '';
    var b = li.querySelector('.token');
    if (!b.dataset.name) b.dataset.name = b.getAttribute('aria-label');
    b.setAttribute('aria-label', b.dataset.name + (m ? ' (' + b.dataset.marks.split('|')[MARKS.indexOf(m) - 1] + ')' : ''));
  }
  document.querySelectorAll('.suspect').forEach(function (li) {
    apply(li);
    li.querySelector('.token').addEventListener('click', function () {
      var cur = MARKS.indexOf(store[li.dataset.key] || '');
      var next = MARKS[(cur + 1) % MARKS.length];
      if (next) store[li.dataset.key] = next; else delete store[li.dataset.key];
      try { localStorage.setItem('unmapped-notebook', JSON.stringify(store)); } catch (e) {}
      apply(li);
    });
  });
})();
