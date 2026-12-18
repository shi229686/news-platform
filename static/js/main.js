document.addEventListener('DOMContentLoaded', function() {
  initMobileMenu();
  initSearchForm();
  initFormValidation();
  initAnnouncementModal();
  initNotificationBadge();
});

function initMobileMenu() {
  var toggleBtn = document.getElementById('sidebarToggle');
  var sidebar = document.getElementById('sidebar');
  if (!toggleBtn || !sidebar) return;

  var overlay = document.createElement('div');
  overlay.className = 'sidebar-overlay';
  overlay.style.cssText = 'display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.4);z-index:199;transition:opacity 0.3s;';
  document.body.appendChild(overlay);

  function openSidebar() {
    sidebar.classList.add('open');
    overlay.style.display = 'block';
    document.body.style.overflow = 'hidden';
  }

  function closeSidebar() {
    sidebar.classList.remove('open');
    overlay.style.display = 'none';
    document.body.style.overflow = '';
  }

  toggleBtn.addEventListener('click', function(e) {
    e.stopPropagation();
    if (sidebar.classList.contains('open')) {
      closeSidebar();
    } else {
      openSidebar();
    }
  });

  overlay.addEventListener('click', closeSidebar);

  document.addEventListener('click', function(e) {
    if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== toggleBtn) {
      closeSidebar();
    }
  });
}

function initSearchForm() {
  var searchInput = document.querySelector('.search-input');
  if (searchInput) {
    searchInput.addEventListener('keydown', function(e) {
      if (e.key === 'Enter') {
        var query = this.value.trim();
        if (query) {
          window.location.href = '/all-news/?q=' + encodeURIComponent(query);
        }
      }
    });
  }
}

function initFormValidation() {
  var forms = document.querySelectorAll('form[data-validate]');
  forms.forEach(function(form) {
    form.addEventListener('submit', function(e) {
      var valid = true;
      var inputs = form.querySelectorAll('[required]');
      inputs.forEach(function(input) {
        var errorEl = input.closest('.form-group').querySelector('.error-message');
        if (!input.value.trim()) {
          valid = false;
          input.style.borderColor = '#f56565';
          if (errorEl) {
            errorEl.textContent = '此项为必填项';
            errorEl.style.display = 'block';
          }
        } else {
          input.style.borderColor = '#e2e8f0';
          if (errorEl) {
            errorEl.textContent = '';
            errorEl.style.display = 'none';
          }
        }
      });

      if (!valid) {
        e.preventDefault();
      }
    });
  });
}

function initAnnouncementModal() {
  var modal = document.getElementById('announcementOverlay');
  if (!modal) return;

  var closeBtn = document.getElementById('announcementClose');
  var bodyEl = document.getElementById('announcementBody');
  var counterEl = document.getElementById('announcementCounter');
  var nextBtn = document.getElementById('announcementNext');
  var doneBtn = document.getElementById('announcementDone');

  var queue = [];
  var currentIdx = 0;

  function getClosedIds() {
    var raw = localStorage.getItem('announcement_dismissed');
    if (!raw) return [];
    var now = Date.now();
    var sevenDays = 7 * 24 * 60 * 60 * 1000;
    var ids = [];
    try {
      var dismissed = JSON.parse(raw);
      for (var id in dismissed) {
        if (now - dismissed[id] < sevenDays) {
          ids.push(parseInt(id));
        }
      }
    } catch (e) {
      return [];
    }
    return ids;
  }

  function addClosedId(id) {
    var raw = localStorage.getItem('announcement_dismissed');
    var dismissed = {};
    try {
      if (raw) dismissed = JSON.parse(raw);
    } catch (e) {}
    dismissed[id] = Date.now();
    localStorage.setItem('announcement_dismissed', JSON.stringify(dismissed));
  }

  function showCurrent() {
    if (currentIdx >= queue.length) {
      modal.style.display = 'none';
      return;
    }
    var ann = queue[currentIdx];
    bodyEl.innerHTML = '<h4>' + escapeHtml(ann.title) + '</h4>' + (ann.content || '');
    bodyEl.dataset.id = ann.id;
    counterEl.textContent = '公告 ' + (currentIdx + 1) + '/' + queue.length;

    var isLast = currentIdx === queue.length - 1;
    nextBtn.style.display = isLast ? 'none' : 'inline-block';
    doneBtn.style.display = isLast ? 'inline-block' : 'none';

    modal.style.display = 'flex';
  }

  function moveNext() {
    if (currentIdx < queue.length) {
      addClosedId(queue[currentIdx].id);
    }
    currentIdx++;
    showCurrent();
  }

  function checkAnnouncement() {
    var closedIds = getClosedIds();
    fetch('/api/announcements/active/')
      .then(function(response) { return response.json(); })
      .then(function(data) {
        var all = data.data || [];
        if (!Array.isArray(all)) all = [];
        queue = [];
        for (var i = 0; i < all.length; i++) {
          if (closedIds.indexOf(all[i].id) === -1) {
            queue.push(all[i]);
          }
        }
        if (queue.length > 0) {
          currentIdx = 0;
          showCurrent();
        }
      })
      .catch(function(err) {
        console.error('获取公告失败:', err);
      });
  }

  function closeModal() {
    modal.style.display = 'none';
    if (bodyEl && bodyEl.dataset.id) {
      addClosedId(parseInt(bodyEl.dataset.id));
    }
  }

  if (closeBtn) {
    closeBtn.addEventListener('click', closeModal);
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', moveNext);
  }

  if (doneBtn) {
    doneBtn.addEventListener('click', function() {
      if (bodyEl && bodyEl.dataset.id) {
        addClosedId(parseInt(bodyEl.dataset.id));
      }
      modal.style.display = 'none';
    });
  }

  modal.addEventListener('click', function(e) {
    if (e.target === modal) {
      closeModal();
    }
  });

  checkAnnouncement();
}

function initNotificationBadge() {
  var badge = document.getElementById('notificationBadge');
  if (!badge) return;

  function fetchUnreadCount() {
    fetch('/api/notifications/unread-count/')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        if (data.code === 200 && data.data.count > 0) {
          badge.textContent = data.data.count > 99 ? '99+' : data.data.count;
          badge.style.display = 'inline-block';
        } else {
          badge.style.display = 'none';
        }
      })
      .catch(function() {});
  }

  fetchUnreadCount();
  setInterval(fetchUnreadCount, 120000);
}

function escapeHtml(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
  });
}

function getCSRFToken() {
  var cookieValue = null;
  var cookies = document.cookie.split(';');
  for (var i = 0; i < cookies.length; i++) {
    var cookie = cookies[i].trim();
    if (cookie.startsWith('csrftoken=')) {
      cookieValue = cookie.substring('csrftoken='.length, cookie.length);
      break;
    }
  }
  return cookieValue;
}

function formatDate(dateStr) {
  var d = new Date(dateStr);
  var year = d.getFullYear();
  var month = String(d.getMonth() + 1).padStart(2, '0');
  var day = String(d.getDate()).padStart(2, '0');
  var hour = String(d.getHours()).padStart(2, '0');
  var min = String(d.getMinutes()).padStart(2, '0');
  return year + '-' + month + '-' + day + ' ' + hour + ':' + min;
}

function timeAgo(dateStr) {
  var now = new Date();
  var date = new Date(dateStr);
  var diff = Math.floor((now - date) / 1000);

  if (diff < 60) return '刚刚';
  if (diff < 3600) return Math.floor(diff / 60) + '分钟前';
  if (diff < 86400) return Math.floor(diff / 3600) + '小时前';
  if (diff < 2592000) return Math.floor(diff / 86400) + '天前';
  return formatDate(dateStr);
}

function toggleAnnouncements() {
  var el = document.getElementById('footerAnnouncement');
  if (!el) return;
  el.classList.toggle('collapsed');
  if (!el.classList.contains('collapsed')) {
    var listEl = el.querySelector('.footer-announcement-list');
    var headerEl = el.querySelector('.footer-announcement-header');
    if (listEl && headerEl) {
      var rect = headerEl.getBoundingClientRect();
      listEl.style.left = Math.max(8, rect.left) + 'px';
      listEl.style.bottom = (window.innerHeight - rect.top + 6) + 'px';
    }
  }
}

function showAnnouncement(title, content) {
  var modal = document.getElementById('announcementOverlay');
  var bodyEl = document.getElementById('announcementBody');
  var counterEl = document.getElementById('announcementCounter');
  var nextBtn = document.getElementById('announcementNext');
  var doneBtn = document.getElementById('announcementDone');
  if (modal && bodyEl) {
    bodyEl.innerHTML = '<h4>' + escapeHtml(title) + '</h4>' + (content || '');
    bodyEl.removeAttribute('data-id');
    if (counterEl) counterEl.textContent = '';
    if (nextBtn) nextBtn.style.display = 'none';
    if (doneBtn) doneBtn.style.display = 'inline-block';
    modal.style.display = 'flex';
  }
}

// The service worker was registered from /static/js/sw.js, so its scope was
// limited to /static/js/ and it only ever cached main.js. It also served
// cache-first assets forever with no version bump, which kept stale CSS/JS on
// returning visitors. Removed rather than half-working.