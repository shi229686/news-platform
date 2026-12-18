
(function () {
  'use strict';
  function boxes() { return Array.prototype.slice.call(document.querySelectorAll('[data-check]')); }
  function selectedIds() { return boxes().filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-check'); }); }
  try {
    var sy = sessionStorage.getItem('consoleListScroll');
    if (sy !== null) { window.scrollTo(0, parseInt(sy, 10) || 0); sessionStorage.removeItem('consoleListScroll'); }
  } catch (e) {}
  function reloadKeepScroll() {
    try { sessionStorage.setItem('consoleListScroll', String(window.scrollY)); } catch (e) {}
    window.location.reload();
  }
  var bulkbar = null;
  var all = document.querySelector('[data-check-all]');

  function refreshBulk() {
    var ids = selectedIds();
    if (!ids.length) { if (bulkbar) { bulkbar.remove(); bulkbar = null; } return; }
    if (!bulkbar) { bulkbar = document.createElement('div'); bulkbar.className = 'bulkbar'; document.body.appendChild(bulkbar); }
    bulkbar.innerHTML = '已选 ' + ids.length + ' 条 ' +
      '<button class="btn sm" type="button" data-bulk="approve">通过</button>' +
      '<button class="btn sm" type="button" data-bulk="offline">下线</button>' +
      '<button class="btn sm" type="button" data-bulk="pin">置顶</button>' +
      '<button class="btn sm" type="button" data-bulk="clear">取消</button>';
  }

  document.addEventListener('change', function (e) {
    if (e.target.matches('[data-check-all]')) {
      boxes().forEach(function (b) { b.checked = e.target.checked; });
      refreshBulk();
    } else if (e.target.matches('[data-check]')) {
      refreshBulk();
    }
  });

  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-bulk]');
    if (t) {
      var action = t.getAttribute('data-bulk');
      if (action === 'clear') {
        boxes().forEach(function (b) { b.checked = false; });
        if (all) all.checked = false;
        refreshBulk();
        return;
      }
      var ids = selectedIds().map(Number);
      window.cFetch('/console/api/news/bulk/', { ids: ids, action: action }).then(function (res) {
        if (res && res.code === 200) reloadKeepScroll();
        else window.cToast((res && res.message) || '操作失败');
      });
      return;
    }
    t = e.target.closest('[data-flag]');
    if (t) {
      var flagKind = t.getAttribute('data-flag');
      var flagId = t.getAttribute('data-id');
      var flagOn = t.classList.contains('on');
      var flagAction = flagKind === 'pinned' ? (flagOn ? 'unpin' : 'pin') : (flagOn ? 'unhot' : 'hot');
      window.cFetch('/console/api/news/bulk/', { ids: [Number(flagId)], action: flagAction }).then(function (res) {
        if (res && res.code === 200) reloadKeepScroll();
        else window.cToast((res && res.message) || '操作失败');
      });
      return;
    }
    t = e.target.closest('[data-toggle-book]');
    if (t) {
      window.cFetch('/console/api/books/' + t.getAttribute('data-toggle-book') + '/toggle/', {}).then(function (res) {
        if (res && res.code === 200) reloadKeepScroll();
        else window.cToast((res && res.message) || '操作失败');
      });
      return;
    }
    t = e.target.closest('[data-close-drawer]');
    if (t) { document.getElementById('drawer-root').innerHTML = ''; return; }
    t = e.target.closest('tr[data-id]');
    if (t && !e.target.closest('a,input,button,label')) {
      var d = t.dataset;
      document.getElementById('drawer-root').innerHTML =
        '<div class="drawer-mask" data-close-drawer></div><aside class="drawer">' +
        '<div class="drawer-head"><h3>' + window.cEsc(d.title) + '</h3>' +
        '<button class="btn ghost sm" data-close-drawer style="margin-left:auto">✕</button></div>' +
        '<div class="drawer-body"><dl class="dl"><dt>作者</dt><dd>' + window.cEsc(d.author) + '</dd>' +
        '<dt>状态</dt><dd>' + window.cEsc(d.label) + '</dd><dt>浏览</dt><dd>' + window.cEsc(d.views) + '</dd>' +
        '<dt>更新时间</dt><dd>' + window.cEsc(d.time) + '</dd></dl>' +
        '<p class="muted small">想改正文、封面或分类，请点「编辑这篇」。</p></div>' +
        '<div class="drawer-foot"><a class="btn primary" href="/console/news/' + d.id + '/edit/">编辑这篇</a></div></aside>';
    }
  });
})();
