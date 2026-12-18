/* 全局 UI：toast 反馈、图片淡入、alert 兜底 */
(function () {
  'use strict';

  var root = null;

  document.documentElement.classList.add('js-fade');

  var FADE_SELECTOR = '.news-card-image img, .book-cover img, .book-detail-cover img, .series-cover img, .ui-media img';

  function ensureRoot() {
    if (root && document.body.contains(root)) return root;
    root = document.createElement('div');
    root.className = 'ui-toast-root';
    root.setAttribute('aria-live', 'polite');
    root.setAttribute('aria-atomic', 'false');
    document.body.appendChild(root);
    return root;
  }

  function toast(message, type, duration) {
    message = (message == null ? '' : String(message)).trim();
    if (!message) return;
    var kind = type || 'info';
    var host = ensureRoot();

    var el = document.createElement('div');
    el.className = 'ui-toast ' + kind;
    el.setAttribute('role', kind === 'error' ? 'alert' : 'status');

    var icon = document.createElement('i');
    icon.className = kind === 'error' ? 'fas fa-circle-exclamation'
      : kind === 'success' ? 'fas fa-circle-check' : 'fas fa-circle-info';
    var text = document.createElement('span');
    text.textContent = message;

    el.appendChild(icon);
    el.appendChild(text);
    host.appendChild(el);

    requestAnimationFrame(function () { el.classList.add('is-show'); });

    var ttl = typeof duration === 'number' ? duration : (kind === 'error' ? 4200 : 2800);
    window.setTimeout(function () {
      el.classList.remove('is-show');
      window.setTimeout(function () { el.remove(); }, 220);
    }, ttl);
  }

  window.toast = toast;

  // 兜底：页面里仍残留 alert() 时也走 toast，不再弹系统框
  window.alert = function (message) { toast(message, 'info'); };


  // 页脚整块折叠（手机端），记住用户选择
  (function () {
    var btn = document.getElementById('footerToggle');
    var panel = document.getElementById('footerDetails');
    if (!btn || !panel) return;
    var KEY = 'footerOpen';

    function apply(open) {
      panel.classList.toggle('is-open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    var saved = null;
    try { saved = localStorage.getItem(KEY); } catch (e) {}
    apply(saved === '1');

    btn.addEventListener('click', function () {
      var open = !panel.classList.contains('is-open');
      apply(open);
      try { localStorage.setItem(KEY, open ? '1' : '0'); } catch (e) {}
    });
  })();

  // 图片淡入：.ui-media 容器内的图片加载完成后显示
  function markLoaded(img) {
    if (img.tagName === 'IMG' && img.matches && img.matches(FADE_SELECTOR)) {
      img.classList.add('is-loaded');
    }
  }

  document.addEventListener('load', function (event) {
    markLoaded(event.target);
  }, true);

  document.addEventListener('error', function (event) {
    markLoaded(event.target);
  }, true);

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll(FADE_SELECTOR).forEach(function (img) {
      if (img.complete) markLoaded(img);
    });
  });
})();
