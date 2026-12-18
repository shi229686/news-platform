from bs4 import BeautifulSoup
from django import template
from django.utils.safestring import mark_safe

from content_control.sanitizer import sanitize_html as _sanitize_html

register = template.Library()

WORD_CLASSES = [
    'MsoNormal', 'MsoTitle', 'MsoSubtitle', 'MsoHeading',
    'MsoList', 'MsoListParagraph', 'MsoTable',
]

JUNK_PREFIXES = ('xmlns:', 'o:', 'v:', 'w:')


def clean_word_html(html):
    """Strip the Microsoft Word noise that survives copy/paste."""
    if not html:
        return ''

    soup = BeautifulSoup(html, 'lxml')

    for element in soup.find_all(class_=WORD_CLASSES):
        element.attrs.pop('class', None)

    for element in soup.find_all():
        if element.name and element.name.startswith('o:'):
            element.decompose()

    for element in soup.find_all():
        style = element.get('style', '')
        if style:
            kept = [p.strip() for p in style.split(';')
                    if p.strip() and not p.strip().startswith(('mso-', 'text-underline:'))]
            if kept:
                element['style'] = '; '.join(kept)
            else:
                element.attrs.pop('style', None)

    for element in soup.find_all():
        for attr in [a for a in element.attrs if a.startswith(JUNK_PREFIXES)]:
            element.attrs.pop(attr, None)

    for element in soup.find_all(['st1:personname', 'st1:place',
                                  'st1:country-region', 'st1:city']):
        element.unwrap()

    return str(soup)


@register.filter(name='sanitize', is_safe=True)
def sanitize_filter(value):
    if not value:
        return ''
    return mark_safe(_sanitize_html(clean_word_html(value)))
