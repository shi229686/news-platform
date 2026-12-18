from django import forms
from django.utils.safestring import mark_safe


class RichEditorWidget(forms.Textarea):
    def __init__(self, attrs=None):
        default_attrs = {'class': 'rich-editor-src'}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(attrs=default_attrs)

    def render(self, name, value, attrs=None, renderer=None):
        textarea_html = super().render(name, value, attrs, renderer)
        widget_id = attrs.get('id', 'id_' + name) if attrs else 'id_' + name

        html = f'''
        <div class="re-wrapper" style="margin-bottom:10px;">
            <div class="re-toolbar" style="display:flex;flex-wrap:wrap;gap:4px;padding:8px;background:#f8f9fa;border:1px solid #ccc;border-bottom:none;border-radius:4px 4px 0 0;">
                <button type="button" class="re-btn" data-cmd="bold" title="粗体"><b>B</b></button>
                <button type="button" class="re-btn" data-cmd="italic" title="斜体"><i>I</i></button>
                <button type="button" class="re-btn" data-cmd="underline" title="下划线"><u>U</u></button>
                <button type="button" class="re-btn" data-cmd="strikeThrough" title="删除线"><s>S</s></button>
                <span style="width:1px;background:#ccc;margin:2px 4px;"></span>
                <button type="button" class="re-btn" data-cmd="formatBlock" data-value="h2" title="标题2">H2</button>
                <button type="button" class="re-btn" data-cmd="formatBlock" data-value="h3" title="标题3">H3</button>
                <span style="width:1px;background:#ccc;margin:2px 4px;"></span>
                <button type="button" class="re-btn" data-cmd="insertUnorderedList" title="无序列表">&#x2630;</button>
                <button type="button" class="re-btn" data-cmd="insertOrderedList" title="有序列表">1.</button>
                <button type="button" class="re-btn" data-cmd="insertHorizontalRule" title="分割线">&mdash;</button>
                <button type="button" class="re-btn" data-cmd="createLink" title="插入链接">&#x1f517;</button>
                <button type="button" class="re-btn" data-cmd="unlink" title="取消链接">&#x2716;</button>
                <button type="button" class="re-btn" data-cmd="img" title="网络图片">&#x1f5bc;</button>
            </div>
            <div class="re-body" contenteditable="true" id="{widget_id}_editor" style="min-height:350px;padding:12px;border:1px solid #ccc;border-top:none;border-radius:0 0 4px 4px;background:#fff;outline:none;line-height:1.8;overflow-y:auto;max-height:650px;font-size:14px;"></div>
        </div>
        {textarea_html}
        <script id="{widget_id}_script">
        (function() {{
            var src = document.getElementById('{widget_id}');
            var editor = document.getElementById('{widget_id}_editor');
            if (!src || !editor) return;
            editor.innerHTML = src.value;

            function sync() {{ src.value = editor.innerHTML; }}

            editor.addEventListener('input', sync);
            editor.addEventListener('blur', sync);
            var form = src.closest('form');
            if (form) form.addEventListener('submit', function() {{ sync(); }});

            var toolbar = editor.parentElement.querySelector('.re-toolbar');
            toolbar.addEventListener('click', function(e) {{
                var btn = e.target.closest('button[data-cmd]');
                if (!btn) return;
                e.preventDefault();
                var cmd = btn.getAttribute('data-cmd');
                var value = btn.getAttribute('data-value') || null;
                editor.focus();
                if (cmd === 'createLink') {{
                    var url = prompt('请输入链接地址:');
                    if (url) document.execCommand('createLink', false, url);
                }} else if (cmd === 'img') {{
                    var url = prompt('请输入网络图片地址:');
                    if (url) {{
                        var img = document.createElement('img');
                        img.src = url;
                        img.style.maxWidth = '100%';
                        img.style.height = 'auto';
                        var sel = window.getSelection();
                        if (sel.rangeCount > 0) sel.getRangeAt(0).insertNode(img);
                        else editor.appendChild(img);
                    }}
                }} else {{
                    document.execCommand(cmd, false, value);
                }}
                sync();
            }});
        }})();
        </script>
        <style>
        .re-btn {{ border:1px solid #ccc; background:#fff; padding:4px 8px; border-radius:3px; cursor:pointer; font-size:13px; min-width:28px; text-align:center; line-height:1.4; }}
        .re-btn:hover {{ background:#e9ecef; }}
        .re-btn:active {{ background:#dee2e6; }}
        .re-body img {{ max-width:100%; height:auto; }}
        .re-body table {{ border-collapse:collapse; width:100%; }}
        .re-body td,.re-body th {{ border:1px solid #ccc; padding:6px; }}
        .re-body blockquote {{ border-left:3px solid #417690; padding-left:12px; margin:10px 0; color:#666; }}
        </style>
        '''
        return mark_safe(html)
