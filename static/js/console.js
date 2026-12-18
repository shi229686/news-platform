
(function () {
  'use strict';

  function getCookie(name) {
    var parts = document.cookie.split(';');
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (p.indexOf(name + '=') === 0) return decodeURIComponent(p.substring(name.length + 1));
    }
    return '';
  }

  window.cEsc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  };

  window.cFetch = function (url, data) {
    return fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken') },
      body: JSON.stringify(data || {})
    }).then(function (r) { return r.json(); })
      .catch(function () { return { code: 0, message: '网络错误，请重试' }; });
  };

  window.cToast = function (msg) {
    var root = document.getElementById('toast-root');
    if (!root) { root = document.createElement('div'); root.id = 'toast-root'; document.body.appendChild(root); }
    root.innerHTML = '<div class="toast"><span>' + window.cEsc(msg) + '</span></div>';
    clearTimeout(window.__cToastTimer);
    window.__cToastTimer = setTimeout(function () { root.innerHTML = ''; }, 3600);
  };
})();
