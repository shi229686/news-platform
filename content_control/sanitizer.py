"""Single source of truth for HTML sanitisation.

Applied on write (so the database only ever holds safe markup) and on read
(defence in depth for rows created before this module existed).
"""
from urllib.parse import urlparse

import bleach
from bleach.css_sanitizer import CSSSanitizer
from bs4 import BeautifulSoup

ALLOWED_TAGS = [
    'p', 'br', 'strong', 'b', 'em', 'i', 'u', 's', 'del',
    'a', 'img', 'ul', 'ol', 'li', 'blockquote', 'pre', 'code',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'span', 'div', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'hr', 'sub', 'sup', 'small', 'mark', 'dl', 'dt', 'dd',
    'figure', 'figcaption', 'video', 'source', 'iframe',
]

ALLOWED_ATTRS = {
    '*': ['class', 'id', 'style'],
    'a': ['href', 'title', 'target', 'rel'],
    'img': ['src', 'alt', 'width', 'height', 'title', 'loading'],
    'td': ['colspan', 'rowspan'],
    'th': ['colspan', 'rowspan'],
}

# Attributes allowed on tags that need a dedicated policy.
_IFRAME_ATTRS = {'width', 'height', 'frameborder', 'allow', 'allowfullscreen', 'style', 'class', 'title'}
_VIDEO_ATTRS = {'src', 'controls', 'poster', 'width', 'height', 'style', 'class', 'preload', 'muted', 'loop', 'playsinline'}
_SOURCE_ATTRS = {'src', 'type'}

# Only these hosts may be embedded as <iframe>; anything else is stripped.
EMBED_HOSTS = {
    'www.youtube.com', 'youtube.com', 'youtu.be', 'www.youtube-nocookie.com',
    'player.bilibili.com', 'www.bilibili.com',
    'player.vimeo.com', 'vimeo.com',
}

ALLOWED_PROTOCOLS = ['http', 'https', 'mailto']

ALLOWED_CSS_PROPERTIES = [
    'width', 'max-width', 'min-width', 'height', 'max-height',
    'display', 'margin', 'margin-top', 'margin-right', 'margin-bottom', 'margin-left',
    'padding', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left',
    'border', 'border-radius', 'border-collapse', 'border-color', 'border-width', 'border-style',
    'color', 'background', 'background-color',
    'font-size', 'font-weight', 'font-style', 'font-family',
    'line-height', 'text-align', 'text-decoration', 'text-indent',
    'vertical-align', 'list-style', 'list-style-type',
    'float', 'overflow', 'overflow-x', 'overflow-y', 'position', 'top', 'left', 'right', 'bottom',
]

_css_sanitizer = CSSSanitizer(allowed_css_properties=ALLOWED_CSS_PROPERTIES)


def _iframe_src_ok(value):
    try:
        parsed = urlparse(value)
    except Exception:
        return False
    if parsed.scheme not in ('http', 'https'):
        return False
    return (parsed.hostname or '').lower() in EMBED_HOSTS


def _attr_allowed(tag, name, value):
    if tag == 'iframe':
        if name == 'src':
            return _iframe_src_ok(value)
        return name in _IFRAME_ATTRS
    if tag == 'video':
        return name in _VIDEO_ATTRS
    if tag == 'source':
        return name in _SOURCE_ATTRS
    tag_attrs = ALLOWED_ATTRS.get(tag)
    if tag_attrs and name in tag_attrs:
        return True
    wildcard = ALLOWED_ATTRS.get('*')
    return bool(wildcard and name in wildcard)


def _drop_disallowed_iframes(html):
    """Bleach only strips the offending attribute, leaving an empty <iframe>.

    Remove embeds pointing anywhere that is not on the allow-list entirely.
    """
    if '<iframe' not in html.lower():
        return html
    soup = BeautifulSoup(html, 'lxml')
    removed = False
    for tag in soup.find_all('iframe'):
        if not _iframe_src_ok(tag.get('src') or ''):
            tag.decompose()
            removed = True
    return str(soup) if removed else html


def sanitize_html(value):
    """Return safe HTML (or '' for empty input)."""
    if not value:
        return ''
    value = _drop_disallowed_iframes(value)
    cleaned = bleach.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=_attr_allowed,
        protocols=ALLOWED_PROTOCOLS,
        css_sanitizer=_css_sanitizer,
        strip=True,
    )
    # Lazy-load images that survived sanitising.
    cleaned = cleaned.replace('<img ', '<img loading="lazy" ')
    return cleaned


def strip_html(value):
    """Plain text extracted from HTML, used for summaries and length checks."""
    if not value:
        return ''
    text = bleach.clean(value, tags=[], attributes={}, strip=True)
    return ' '.join(text.split())
