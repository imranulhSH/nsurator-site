(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  function seen(el, fn, o) { if (!('IntersectionObserver' in window)) { fn(true); return; } new IntersectionObserver(function (e) { fn(e[e.length - 1].isIntersecting); }, o || {}).observe(el); }

  /* headings arrive once */
  $$('.rise').forEach(function (el) { seen(el, function (v) { if (v) el.classList.add('in'); }, { rootMargin: '0px 0px -12% 0px' }); });

  /* first screen: one film on every device; the button fills like the app's play button */
  (function () {
    var hero = $('.hero'), btns = $$('.films button'), amb = $$('.hero .amb i'), sets = $$('.trio .scr'), n = 0, t = 0, last = 0, on = true, auto = !still, SPAN = 6500;
    function show(k) {
      n = k; t = 0;
      btns.forEach(function (b, i) { b.setAttribute('aria-pressed', i === k); b.style.setProperty('--p', auto ? 0 : 1); });
      amb.forEach(function (b, i) { b.classList.toggle('on', i === k); });
      sets.forEach(function (s) { $$('img', s).forEach(function (m, i) { if (m.dataset.src && (i === k || i === (k + 1) % 3)) { m.src = m.dataset.src; m.removeAttribute('data-src'); } m.classList.toggle('on', i === k); }); });
    }
    btns.forEach(function (b, i) { b.addEventListener('click', function () { auto = false; show(i); }); });
    seen(hero, function (v) { on = v; });
    function tick(now) {
      if (!auto) return;
      var d = Math.min(now - last, 100); last = now;
      if (on && !document.hidden) { t += d; if (t >= SPAN) show((n + 1) % 3); btns[n].style.setProperty('--p', (t / SPAN).toFixed(3)); }
      requestAnimationFrame(tick);
    }
    show(0);
    if (auto) requestAnimationFrame(function (now) { last = now; requestAnimationFrame(tick); });
  })();

  /* one film in three shots: the scroll picks the shot */
  (function () {
    var s = $('.scene'), li = $$('.fmt li'), ext = $('.file b'), k = 0, on = false;
    function step() {
      var r = s.getBoundingClientRect(), room = r.height - innerHeight, p = room > 0 ? -r.top / room : 0, n = p < .3 ? 0 : p < .66 ? 1 : 2;
      if (s.dataset.step !== String(n)) s.dataset.step = n;
    }
    addEventListener('scroll', step, { passive: true }); addEventListener('resize', step); step();
    function lit(i) { li.forEach(function (e, j) { e.classList.toggle('on', j === i); }); ext.textContent = li[i].dataset.ext; }
    lit(0); seen(s, function (v) { on = v; });
    if (!still) setInterval(function () { if (on && !document.hidden && s.dataset.step === '0') { k = (k + 1) % li.length; lit(k); } }, 900);
  })();

  /* file names turn into films */
  (function () { var m = $('.match'); seen($('.shelf'), function (v) { if (v) setTimeout(function () { m.classList.add('go'); }, still ? 0 : 500); }, { threshold: .35 }); })();

  /* four homes */
  (function () {
    var s = $('.looks'), b = $$('.row button'), amb = $$('.looks .amb i'), row = $('.row');
    function show(k) { if (s.dataset.n === String(k)) return; s.dataset.n = k; b.forEach(function (e, i) { e.setAttribute('aria-pressed', i === k); }); amb.forEach(function (e, i) { e.classList.toggle('on', i === k); }); }
    b.forEach(function (e, i) {
      e.addEventListener('click', function () { show(i); if (row.scrollWidth > row.clientWidth) row.scrollTo({ left: e.offsetLeft - (row.clientWidth - e.offsetWidth) / 2, behavior: still ? 'auto' : 'smooth' }); });
      e.addEventListener('mouseenter', function () { if (matchMedia('(hover:hover)').matches) show(i); });
    });
    row.addEventListener('scroll', function () { var c = row.scrollLeft + row.clientWidth / 2, d = b.map(function (e) { return Math.abs(e.offsetLeft + e.offsetWidth / 2 - c); }); show(d.indexOf(Math.min.apply(null, d))); }, { passive: true });
  })();

  /* tabs: Mac, halls */
  function tabs(box, panels, after) {
    var t = $$('[role=tab]', box);
    function show(k, focus) {
      t.forEach(function (e, i) { e.setAttribute('aria-selected', i === k); e.tabIndex = i === k ? 0 : -1; });
      panels.forEach(function (p, i) { p.classList.toggle('on', i === k); p.hidden = false; });
      if (focus) t[k].focus(); if (after) after(k);
    }
    t.forEach(function (e, i) {
      e.addEventListener('click', function () { show(i); });
      e.addEventListener('keydown', function (ev) { var d = { ArrowRight: 1, ArrowLeft: -1 }[ev.key]; if (d) { ev.preventDefault(); show((i + d + t.length) % t.length, true); } });
    });
    return show;
  }
  tabs($('.mac'), $$('.mac .panel'));
  tabs($('.vis'), $$('.vis .hall'));

  /* TV: the recordings play one after another */
  (function () {
    var v = $$('.tv video'), stop = $('.stop'); if (!v.length) return;
    var n = 0, on = false, halt = still, btn = $$('.tv [role=tab]');
    function run() { v.forEach(function (e, i) { if (i === n && on && !halt && !document.hidden) { if (!e.src) e.src = e.dataset.src; var p = e.play(); if (p) p.catch(function () {}); } else e.pause(); }); stop.setAttribute('aria-pressed', halt); stop.setAttribute('aria-label', halt ? stop.dataset.go : stop.dataset.st); }
    var show = tabs($('.tv'), v, function (k) { n = k; if (v[k].src) v[k].currentTime = 0; btn.forEach(function (b) { b.style.setProperty('--p', 1); }); run(); });
    v.forEach(function (e, i) {
      e.addEventListener('ended', function () { if (i === n) show((i + 1) % v.length); });
      e.addEventListener('timeupdate', function () { if (i === n && e.duration) btn[i].style.setProperty('--p', (e.currentTime / e.duration).toFixed(3)); });
    });
    stop.addEventListener('click', function () { halt = !halt; run(); });
    document.addEventListener('visibilitychange', run);
    seen($('.set'), function (x) { on = x; run(); }, { threshold: .3 });
  })();

  /* where you are */
  (function () {
    var a = $$('.bar nav a[href^="#"]'), s = a.map(function (e) { return $(e.getAttribute('href')); });
    function at() { var k = -1, y = innerHeight * .4; s.forEach(function (e, i) { if (e.getBoundingClientRect().top <= y) k = i; }); if ($('.drawer').getBoundingClientRect().bottom < y) k = -1; a.forEach(function (e, i) { e.classList.toggle('on', i === k); }); }
    addEventListener('scroll', at, { passive: true }); at();
  })();
})();
