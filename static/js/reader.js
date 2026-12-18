
(function () {
  'use strict';
  var body = document.querySelector('.news-detail .article-body');
  var btns = document.querySelectorAll('.rt-fs button');
  if (!body || !btns.length) return;

  function apply(px) {
    body.style.fontSize = px + 'px';
    for (var i = 0; i < btns.length; i++) {
      btns[i].classList.toggle('on', btns[i].getAttribute('data-fs') === String(px));
    }
  }
  for (var i = 0; i < btns.length; i++) {
    btns[i].addEventListener('click', function () {
      var px = parseInt(this.getAttribute('data-fs'), 10);
      try { localStorage.setItem('rmws_font_size', String(px)); } catch (e) {}
      apply(px);
    });
  }
  try {
    var saved = parseInt(localStorage.getItem('rmws_font_size'), 10);
    if (saved === 15 || saved === 18 || saved === 21) apply(saved);
  } catch (e) {}
})();


/* ---------------- 首页 Hero 轮播 ---------------- */
(function () {
  'use strict';
  var wrap = document.getElementById('rtHero');
  if (!wrap) return;
  var slides = wrap.querySelectorAll('.rt-hero-slide');
  var dots = wrap.querySelectorAll('.rt-hero-dot');
  if (slides.length < 2) return;

  var idx = 0;
  var timer = null;
  var reduce = false;
  try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}

  function show(n) {
    idx = ((n % slides.length) + slides.length) % slides.length;
    for (var i = 0; i < slides.length; i++) {
      var on = i === idx;
      slides[i].classList.toggle('is-active', on);
      slides[i].setAttribute('aria-hidden', on ? 'false' : 'true');
      slides[i].tabIndex = on ? 0 : -1;
    }
    for (var j = 0; j < dots.length; j++) dots[j].classList.toggle('on', j === idx);
  }
  function stop() { if (timer) { clearInterval(timer); timer = null; } }
  function start() {
    if (reduce) return;
    stop();
    timer = setInterval(function () { show(idx + 1); }, 6000);
  }

  for (var d = 0; d < dots.length; d++) {
    dots[d].addEventListener('click', function () {
      var k = Array.prototype.indexOf.call(dots, this);
      show(k); start();
    });
  }
  var prev = wrap.querySelector('.rt-hero-prev');
  var next = wrap.querySelector('.rt-hero-next');
  if (prev) prev.addEventListener('click', function () { show(idx - 1); start(); });
  if (next) next.addEventListener('click', function () { show(idx + 1); start(); });

  var touchX = null;
  wrap.addEventListener('touchstart', function (e) { touchX = e.touches[0].clientX; }, { passive: true });
  wrap.addEventListener('touchend', function (e) {
    if (touchX === null) return;
    var dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 40) { show(idx + (dx < 0 ? 1 : -1)); start(); }
    touchX = null;
  }, { passive: true });

  wrap.addEventListener('mouseenter', stop);
  wrap.addEventListener('mouseleave', start);
  document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else start(); });

  show(0);
  start();
})();


/* ---------------- 侧栏·小轮播 ---------------- */
(function () {
  'use strict';
  var box = document.getElementById('rtMiniCarousel');
  if (!box) return;
  var slides = box.querySelectorAll('.rt-mini-slide');
  var dots = box.querySelectorAll('.rt-mini-dot');
  if (slides.length < 2) return;
  var idx = 0, timer = null;
  var reduce = false;
  try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}

  function show(n) {
    idx = ((n % slides.length) + slides.length) % slides.length;
    for (var i = 0; i < slides.length; i++) slides[i].classList.toggle('is-active', i === idx);
    for (var j = 0; j < dots.length; j++) dots[j].classList.toggle('on', j === idx);
  }
  function stop() { if (timer) { clearInterval(timer); timer = null; } }
  function start() { if (reduce) return; stop(); timer = setInterval(function () { show(idx + 1); }, 5000); }

  for (var d = 0; d < dots.length; d++) {
    dots[d].addEventListener('click', function () {
      show(Array.prototype.indexOf.call(dots, this)); start();
    });
  }
  box.addEventListener('mouseenter', stop);
  box.addEventListener('mouseleave', start);
  document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else start(); });

  show(0); start();
})();
