/* Unmapped Past: tiny helpers, no dependencies. Notebook marks stay in the visitor's own browser. */
(function () {
  var lb = document.getElementById('lightbox');
  var body = lb && lb.querySelector('.lb-body');
  function closeLb() { lb.hidden = true; body.innerHTML = ''; document.body.classList.remove('noscroll'); }
  document.addEventListener('click', function (e) {
    var z = e.target.closest('.zoom');
    if (z && lb) {
      body.innerHTML = '';
      var clone = z.querySelector('.frame').cloneNode(true);
      clone.classList.add('big');
      body.appendChild(clone);
      var cap = z.parentElement.querySelector('figcaption');
      if (cap) { var c = document.createElement('div'); c.className = 'lb-cap'; c.innerHTML = cap.innerHTML; body.appendChild(c); }
      lb.hidden = false; document.body.classList.add('noscroll'); return;
    }
    if (e.target.classList.contains('lb-close') || e.target === lb) closeLb();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && lb && !lb.hidden) closeLb(); });

  var MARKS = ['', 'maybe', 'no', 'yes'];
  var store = {};
  try { store = JSON.parse(localStorage.getItem('unmapped-notebook') || '{}'); } catch (e) { store = {}; }
  function apply(li) {
    var m = store[li.dataset.key] || '';
    MARKS.forEach(function (k) { if (k) li.classList.remove('mark-' + k); });
    if (m) li.classList.add('mark-' + m);
    li.querySelector('.tk').textContent = { maybe: '?', no: '\u2717', yes: '\u2713' }[m] || '';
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
