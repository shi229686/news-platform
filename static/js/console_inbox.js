
(function () {
  'use strict';
  var dataEl = document.getElementById('inbox-data');
  if (!dataEl) return;
  var items = [];
  try { items = JSON.parse(dataEl.textContent || '[]'); } catch (e) { items = []; }
  if (!items.length) return;
  var tab = window.CONSOLE_TAB || 'news';
  var done = {};
  var sel = items.length ? items[0].id : null;
  var modal = null;
  var REASONS = ['标题党', '内容不完整', '与栏目不符', '疑似广告', '其他'];
  var isMobile = window.matchMedia('(max-width:760px)').matches;
  var mobileDetail = false;

  function esc(s) { return window.cEsc(s); }
  function active() { return items.filter(function (x) { return !done[x.id]; }); }
  function cur() {
    for (var i = 0; i < items.length; i++) { if (items[i].id === sel) return items[i]; }
    return null;
  }

  function qitem(x) {
    var who = tab === 'news' ? x.author : (tab === 'comments' ? x.user : x.reporter);
    var sub = tab === 'news' ? (x.cat + ' · ' + x.time) : (tab === 'comments' ? x.on : x.target);
    var label = tab === 'news' ? x.title : (tab === 'comments' ? x.content : (x.reason + ' · ' + x.target));
    return '<div class="q-item' + (x.id === sel ? ' on' : '') + '" data-sel="' + x.id + '">' +
      '<div class="q-top"><span class="avatar sm" style="background:' + x.color + '">' + esc(x.initial) + '</span>' + esc(who) +
      '<span style="margin-left:auto">' + esc(x.time) + '</span></div>' +
      '<div class="q-title">' + esc(label) + '</div><div class="q-sub">' + esc(sub) + '</div></div>';
  }

  function preview(x) {
    if (tab === 'news') {
      var cover = x.cover
        ? '<img class="pv-cover" src="' + esc(x.cover) + '" alt="" style="width:100%;object-fit:cover">'
        : '<div class="pv-cover" style="background:linear-gradient(135deg,#1e3a8a,#7dd3fc)"></div>';
      return '<div class="pv-kind">投稿预览</div><h1 class="pv-title">' + esc(x.title) + '</h1>' +
        '<div class="pv-meta"><span class="avatar sm" style="background:' + x.color + '">' + esc(x.initial) + '</span>' +
        esc(x.author) + ' · ' + esc(x.time) + ' · ' + esc(x.cat) + '</div>' +
        cover + '<div class="pv-body">' + x.content + '</div>';
    }
    if (tab === 'comments') {
      return '<div class="pv-kind">评论预览</div><div class="pv-meta"><span class="avatar sm" style="background:' + x.color + '">' +
        esc(x.initial) + '</span>' + esc(x.user) + ' · ' + esc(x.time) + '</div>' +
        '<p style="font-size:19px;line-height:1.7;font-weight:500;margin:10px 0 16px">' + esc(x.content) + '</p>' +
        '<div class="pv-meta">来自 ' + esc(x.on) + '</div>';
    }
    return '<div class="pv-kind">举报详情</div><h1 class="pv-title" style="font-size:22px">' + esc(x.reason) + '</h1>' +
      '<div class="pv-meta">举报人 ' + esc(x.reporter) + ' · ' + esc(x.time) + '</div>' +
      '<p class="pv-body" style="font-size:14px;color:var(--ink-2)">' + esc(x.detail) + '</p>' +
      '<div class="card" style="padding:14px;background:var(--bg);font-size:14px;line-height:1.7">' + esc(x.content) + '</div>';
  }

  function ctx(x) {
    var h = '';
    if (tab === 'news') {
      h = '<div class="card ctx-card"><div class="ctx-person"><span class="avatar">' + esc(x.initial) + '</span>' +
        '<div><div class="ctx-name">' + esc(x.author) + '</div><div class="ctx-sub">' + esc(x.handle) + '</div></div></div>' +
        '<div class="ctx-stats"><div><b>' + x.stats.posts + '</b><span>投稿</span></div>' +
        '<div><b>' + x.stats.ok + '</b><span>通过</span></div>' +
        '<div><b>' + x.stats.no + '</b><span>驳回</span></div></div>' +
        (x.note ? '<div class="ctx-note">' + esc(x.note) + '</div>' : '') + '</div>';
    } else if (tab === 'comments') {
      h = '<div class="card ctx-card"><div class="ctx-person"><span class="avatar" style="background:' + x.color + '">' +
        esc(x.initial) + '</span><div><div class="ctx-name">' + esc(x.user) + '</div>' +
        '<div class="ctx-sub">评论 ' + x.stats.comments + ' 条</div></div></div>' +
        '<div class="ctx-stats"><div><b>' + x.stats.comments + '</b><span>评论</span></div>' +
        '<div><b>' + x.stats.ok + '</b><span>通过</span></div>' +
        '<div><b>' + x.stats.no + '</b><span>驳回</span></div></div></div>';
    } else {
      h = '<div class="card ctx-card"><div class="ctx-person"><span class="avatar" style="background:' + x.color + '">' +
        esc(x.initial) + '</span><div><div class="ctx-name">' + esc(x.reporter) + '</div>' +
        '<div class="ctx-sub">举报人</div></div></div></div>';
    }
    var acts = tab === 'reports'
      ? '<button class="btn ghost block" data-act="dismiss">忽略</button><button class="btn primary block" data-act="resolve">确认违规</button>'
      : '<button class="btn primary block" data-act="approve">通过 <kbd>A</kbd></button><button class="btn ghost block" data-act="reject">驳回 <kbd>R</kbd></button>';
    return h + '<div class="card ctx-actions">' + acts + '</div>' +
      '<div class="kbd-hint"><span class="kbd">J</span> <span class="kbd">K</span> 切换 · <span class="kbd">A</span> 通过 · <span class="kbd">R</span> 驳回</div>';
  }

  function paint() {
    var arr = active();
    if (!arr.length) { window.location.reload(); return; }
    if (!cur()) sel = arr[0].id;
    document.getElementById('queue').innerHTML = arr.map(qitem).join('');
    document.getElementById('preview').innerHTML = preview(cur());
    document.getElementById('ctx').innerHTML = ctx(cur());
    paintMobileDetail();
  }

  function paintMobileDetail() {
    var root = document.getElementById('m-detail-root');
    if (!root) return;
    if (!mobileDetail) { root.innerHTML = ''; return; }
    var x = cur();
    if (!x) { mobileDetail = false; root.innerHTML = ''; return; }
    var acts = tab === 'reports'
      ? '<button class="btn ghost" style="flex:1" data-act="dismiss">忽略</button><button class="btn primary" style="flex:1" data-act="resolve">确认违规</button>'
      : '<button class="btn ghost" style="flex:1" data-act="reject">驳回</button><button class="btn primary" style="flex:1" data-act="approve">通过</button>';
    root.innerHTML = '<div class="m-detail">' +
      '<button class="btn ghost sm" data-m-back>← 返回待办</button>' +
      '<div style="margin-top:12px">' + preview(x) + '</div>' +
      '<div style="margin-top:16px">' + ctx(x) + '</div>' +
      '</div><div class="m-bar">' + acts + '</div>';
  }

  function paintModal() {
    var root = document.getElementById('modal-root');
    if (!root) return;
    if (!modal) { root.innerHTML = ''; return; }
    root.innerHTML = '<div class="modal-mask"><div class="modal">' +
      '<h3>驳回这' + (tab === 'news' ? '条投稿' : '条评论') + '</h3>' +
      '<div class="hint">写一句原因，作者会收到通知。</div>' +
      '<div class="reasons">' + REASONS.map(function (r) {
        return '<button type="button" class="reason' + (modal.reason === r ? ' on' : '') + '" data-reason="' + r + '">' + r + '</button>';
      }).join('') + '</div>' +
      '<textarea id="rejectText" placeholder="补充说明（可选）">' + esc(modal.reason) + '</textarea>' +
      '<div class="modal-foot"><button class="btn" data-modal-cancel>取消</button>' +
      '<button class="btn primary" data-modal-confirm>确认驳回</button></div></div></div>';
    var ta = document.getElementById('rejectText');
    if (ta) ta.focus();
  }

  function doReview(action, reason) {
    var x = cur();
    if (!x) return;
    var url = (tab === 'news' ? '/api/review/news/' : '/api/review/comments/') + x.id + '/action/';
    window.cFetch(url, { action: action, reason: reason || '' }).then(function (res) {
      if (res && res.code === 200) {
        done[x.id] = true;
        modal = null;
        mobileDetail = false;
        paintModal();
        paint();
        window.cToast(action === 'approve' ? '已通过' : '已驳回');
      } else {
        window.cToast((res && res.message) || '操作失败');
      }
    });
  }

  function doReport(action) {
    var x = cur();
    if (!x) return;
    window.cFetch('/console/api/reports/' + x.id + '/', { action: action, feedback: '' }).then(function (res) {
      if (res && res.code === 200) {
        done[x.id] = true;
        mobileDetail = false;
        paint();
        window.cToast(action === 'resolve' ? '已确认违规' : '已忽略');
      } else {
        window.cToast((res && res.message) || '操作失败');
      }
    });
  }

  document.addEventListener('click', function (e) {
    var mb = e.target.closest('[data-m-back]');
    if (mb) { mobileDetail = false; paint(); return; }
    var t = e.target.closest('[data-sel]');
    if (t) { sel = parseInt(t.getAttribute('data-sel'), 10); if (isMobile) mobileDetail = true; paint(); return; }
    t = e.target.closest('[data-act]');
    if (t) {
      var act = t.getAttribute('data-act');
      if (act === 'approve') doReview('approve');
      else if (act === 'reject') { modal = { reason: '' }; paintModal(); }
      else if (act === 'dismiss') doReport('dismiss');
      else if (act === 'resolve') doReport('resolve');
      return;
    }
    t = e.target.closest('[data-reason]');
    if (t && modal) {
      modal.reason = t.getAttribute('data-reason');
      var ta = document.getElementById('rejectText');
      if (ta) ta.value = modal.reason;
      var rs = document.querySelectorAll('.reason');
      for (var z = 0; z < rs.length; z++) rs[z].classList.toggle('on', rs[z].getAttribute('data-reason') === modal.reason);
      return;
    }
    t = e.target.closest('[data-modal-cancel]');
    if (t) { modal = null; paintModal(); return; }
    t = e.target.closest('[data-modal-confirm]');
    if (t && modal) {
      var ta2 = document.getElementById('rejectText');
      var reason = ta2 ? ta2.value : modal.reason;
      doReview('reject', reason);
      return;
    }
    if (e.target.classList && e.target.classList.contains('modal-mask')) { modal = null; paintModal(); }
  });

  document.addEventListener('keydown', function (e) {
    var el = e.target;
    if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)) return;
    if (modal) { if (e.key === 'Escape') { modal = null; paintModal(); } return; }
    var k = e.key.toLowerCase();
    if (k === 'j' || k === 'arrowdown') { e.preventDefault(); var arr = active(); for (var i = 0; i < arr.length; i++) { if (arr[i].id === sel) { if (arr[i + 1]) sel = arr[i + 1].id; paint(); break; } } }
    else if (k === 'k' || k === 'arrowup') { e.preventDefault(); var a2 = active(); for (var j = 0; j < a2.length; j++) { if (a2[j].id === sel) { if (a2[j - 1]) sel = a2[j - 1].id; paint(); break; } } }
    else if (k === 'a') doReview('approve');
    else if (k === 'r') { modal = { reason: '' }; paintModal(); }
  });

  paint();
})();
