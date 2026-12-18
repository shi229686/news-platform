function execCmd(cmd, value) {
    value = value || null;
    document.execCommand(cmd, false, value);
    document.getElementById('editor').focus();
}

function insertHeading(level) {
    document.execCommand('formatBlock', false, 'h' + level);
}

function insertLink() {
    var url = prompt('请输入链接地址：');
    if (url) {
        document.execCommand('createLink', false, url);
    }
}

function insertWebImage() {
    var url = prompt('请输入网络图片地址：');
    if (url) {
        var width = prompt('请输入图片宽度（例如：100%、50%、500px），默认：100%', '100%');
        var img = document.createElement('img');
        img.src = url;
        img.style.maxWidth = width || '100%';
        img.style.height = 'auto';
        img.style.display = 'block';
        img.style.margin = '20px auto';
        img.style.borderRadius = '4px';

        var sel = window.getSelection();
        if (sel.rangeCount > 0) {
            var range = sel.getRangeAt(0);
            range.insertNode(img);
        } else {
            document.getElementById('editor').appendChild(img);
        }
    }
}

function handleImageUpload(event) {
    var file = event.target.files[0];
    if (!file) return;

    var formData = new FormData();
    formData.append('image', file);

    var csrf = getCSRFToken();

    fetch('/api/upload/image/', {
        method: 'POST',
        headers: csrf ? { 'X-CSRFToken': csrf } : {},
        body: formData
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.success) {
            var width = prompt('请输入图片宽度（例如：100%、50%、500px），默认：100%', '100%');
            var img = document.createElement('img');
            img.src = data.url;
            img.style.maxWidth = width || '100%';
            img.style.height = 'auto';
            img.style.display = 'block';
            img.style.margin = '20px auto';
            img.style.borderRadius = '4px';

            var sel = window.getSelection();
            if (sel.rangeCount > 0) {
                var range = sel.getRangeAt(0);
                range.insertNode(img);
            } else {
                document.getElementById('editor').appendChild(img);
            }
        } else {
            alert('上传失败：' + (data.message || ''));
        }
    })
    .catch(function(err) {
        console.error(err);
        alert('上传失败，请重试');
    });

    event.target.value = '';
}

function insertVideo() {
    var url = prompt('请输入视频地址（支持 mp4/webm/ogg/mov 或 YouTube/Bilibili/Vimeo链接）：');
    if (!url) return;

    var width = prompt('请输入视频宽度（例如：100%、80%、600px），默认：100%', '100%');

    var isDirectVideo = /\.(mp4|webm|ogg|mov)(\?|$)/.test(url.toLowerCase());

    if (isDirectVideo) {
        var video = document.createElement('video');
        video.src = url;
        video.controls = true;
        video.style.maxWidth = width || '100%';
        video.style.height = 'auto';
        video.style.display = 'block';
        video.style.margin = '20px auto';
        video.style.borderRadius = '4px';

        var sel = window.getSelection();
        if (sel.rangeCount > 0) {
            var range = sel.getRangeAt(0);
            range.insertNode(video);
        } else {
            document.getElementById('editor').appendChild(video);
        }
    } else {
        var embedUrl = parseEmbedUrl(url.trim());
        if (!embedUrl) {
            alert('无法识别的视频地址，请使用 mp4/webm/ogg/mov 或 YouTube/Bilibili/Vimeo 链接');
            return;
        }

        var wrapper = document.createElement('div');
        wrapper.style.maxWidth = width || '100%';
        wrapper.style.margin = '20px auto';
        wrapper.style.position = 'relative';
        wrapper.style.paddingBottom = '56.25%';
        wrapper.style.height = '0';
        wrapper.style.overflow = 'hidden';

        var iframe = document.createElement('iframe');
        iframe.src = embedUrl;
        iframe.style.position = 'absolute';
        iframe.style.top = '0';
        iframe.style.left = '0';
        iframe.style.width = '100%';
        iframe.style.height = '100%';
        iframe.style.borderRadius = '4px';
        iframe.setAttribute('frameborder', '0');
        iframe.setAttribute('allowfullscreen', '');
        iframe.setAttribute('allow', 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture');
        wrapper.appendChild(iframe);

        var sel = window.getSelection();
        if (sel.rangeCount > 0) {
            var range = sel.getRangeAt(0);
            range.insertNode(wrapper);
        } else {
            document.getElementById('editor').appendChild(wrapper);
        }
    }
}

function parseEmbedUrl(url) {
    var ytMatch = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([\w-]+)/);
    if (ytMatch) {
        return 'https://www.youtube.com/embed/' + ytMatch[1];
    }
    var vimeoMatch = url.match(/vimeo\.com\/(\d+)/);
    if (vimeoMatch) {
        return 'https://player.vimeo.com/video/' + vimeoMatch[1];
    }
    var biliMatch = url.match(/bilibili\.com\/video\/(BV[\w]+)/);
    if (biliMatch) {
        return 'https://player.bilibili.com/player.html?bvid=' + biliMatch[1];
    }
    return null;
}

function insertTable() {
    var rows = parseInt(prompt('行数：', '3'), 10);
    var cols = parseInt(prompt('列数：', '3'), 10);
    if (isNaN(rows) || isNaN(cols) || rows < 1 || cols < 1) return;
    rows = Math.min(Math.max(rows, 1), 15);
    cols = Math.min(Math.max(cols, 1), 10);

    var table = document.createElement('table');
    table.className = 'table table-bordered';
    table.style.margin = '20px 0';

    var thead = document.createElement('thead');
    var headerRow = document.createElement('tr');
    for (var c = 0; c < cols; c++) {
        var th = document.createElement('th');
        th.contentEditable = 'true';
        th.textContent = '表头' + (c + 1);
        headerRow.appendChild(th);
    }
    thead.appendChild(headerRow);
    table.appendChild(thead);

    var tbody = document.createElement('tbody');
    for (var r = 0; r < rows; r++) {
        var tr = document.createElement('tr');
        for (var c = 0; c < cols; c++) {
            var td = document.createElement('td');
            td.contentEditable = 'true';
            td.textContent = '';
            tr.appendChild(td);
        }
        tbody.appendChild(tr);
    }
    table.appendChild(tbody);

    var sel = window.getSelection();
    if (sel.rangeCount > 0) {
        var range = sel.getRangeAt(0);
        range.insertNode(table);
    } else {
        document.getElementById('editor').appendChild(table);
    }
}

function getCSRFToken() {
    var cookies = document.cookie.split(';');
    for (var i = 0; i < cookies.length; i++) {
        var c = cookies[i].trim();
        if (c.startsWith('csrftoken=')) {
            return c.substring('csrftoken='.length);
        }
    }
    var token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}

document.addEventListener('DOMContentLoaded', function() {
    var editor = document.getElementById('editor');
    if (!editor) return;

    editor.addEventListener('dblclick', function(e) {
        var target = e.target;

        if (target.tagName === 'IMG') {
            e.preventDefault();
            var newSrc = prompt('修改图片地址：', target.src);
            if (newSrc !== null && newSrc.trim()) {
                target.src = newSrc.trim();
            }
            var newWidth = prompt('修改图片宽度：', target.style.maxWidth || '100%');
            if (newWidth !== null) {
                target.style.maxWidth = newWidth.trim() || '100%';
            }
        }

        if (target.tagName === 'IFRAME') {
            e.preventDefault();
            var parentDiv = target.closest('div');
            var newUrl = prompt('修改嵌入地址：', target.src);
            if (newUrl !== null && newUrl.trim()) {
                target.src = newUrl.trim();
            }
            if (parentDiv) {
                var newWidth = prompt('修改视频宽度：', parentDiv.style.maxWidth || '100%');
                if (newWidth !== null) {
                    parentDiv.style.maxWidth = newWidth.trim() || '100%';
                }
            }
        }

        if (target.tagName === 'VIDEO') {
            e.preventDefault();
            var newSrc = prompt('修改视频地址：', target.src);
            if (newSrc !== null && newSrc.trim()) {
                target.src = newSrc.trim();
            }
            var newWidth = prompt('修改视频宽度：', target.style.maxWidth || '100%');
            if (newWidth !== null) {
                target.style.maxWidth = newWidth.trim() || '100%';
            }
        }

        if (target.tagName === 'TD' || target.tagName === 'TH') {
            return;
        }
    });

    var form = editor.closest('form');
    if (form) {
        form.addEventListener('submit', function() {
            var contentInput = document.getElementById('contentInput');
            if (contentInput) {
                contentInput.value = editor.innerHTML;
            }
        });
    }
});
