
(function () {
  'use strict';
  var root = document.getElementById('editor-root');
  if (!root) return;
  var id = root.getAttribute('data-id') || '';
  var nextUrl = root.getAttribute('data-next') || '/console/news/';
  var title = document.getElementById('edTitle');
  var editor = document.getElementById('editor');
  var autosave = document.getElementById('autosave');

  function mark() { if (autosave) autosave.textContent = '未保存的修改'; }
  ['input', 'change'].forEach(function (ev) { root.addEventListener(ev, mark); });

  function vals(sel) {
    return Array.prototype.slice.call(document.querySelectorAll(sel))
      .filter(function (c) { return c.checked; })
      .map(function (c) { return parseInt(c.value, 10); });
  }

  function collect(status) {
    var sched = document.getElementById('scheduledAt').value;
    return {
      id: id ? parseInt(id, 10) : null,
      title: title.value,
      content: editor.innerHTML,
      cover_image: document.getElementById('coverImage').value.trim(),
      video_url: document.getElementById('videoUrl').value.trim(),
      scheduled_at: sched ? new Date(sched).toISOString() : null,
      category_ids: vals('.ed-cat'),
      tag_ids: vals('.ed-tag'),
      collection_ids: vals('.ed-col'),
      is_pinned: document.getElementById('isPinned').checked,
      is_hot: document.getElementById('isHot').checked,
      status: status
    };
  }

  function save(publish) {
    var status;
    if (publish) status = 'approved';
    else if (id) status = document.getElementById('edStatus').value;
    else status = 'pending';

    var data = collect(status);
    if ((data.title || '').trim().length < 2) { window.cToast('标题至少 2 个字符'); return; }
    var text = (data.content || '').replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').trim();
    if (text.length < 5) { window.cToast('内容至少 5 个字符'); return; }
    if (autosave) autosave.textContent = '保存中…';
    window.cFetch('/console/api/news/save/', data).then(function (res) {
      if (res && res.code === 200) {
        window.location.href = nextUrl;
      } else {
        if (autosave) autosave.textContent = '保存失败';
        window.cToast((res && res.message) || '保存失败');
      }
    });
  }

  document.getElementById('btnPublish').addEventListener('click', function () { save(true); });
  document.getElementById('btnDraft').addEventListener('click', function () { save(false); });
})();
