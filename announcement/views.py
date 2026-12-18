import re

from django.core.cache import cache
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Announcement

CACHE_KEY = 'rmws:announcement:active:v2'


def wrap_paragraphs(content):
    """Turn newline separated plain text into <p> blocks.

    Input has already been sanitised by Announcement.save(); the escaping here
    keeps the function safe even when called with raw text.
    """
    if not content:
        return ''
    from django.utils.html import escape
    cleaned = re.sub(r'</?p[^>]*>', '', content)
    lines = re.split(r'\r?\n', cleaned.strip())
    paragraphs = [escape(line.strip()) for line in lines if line.strip()]
    return '\n'.join('<p>' + p + '</p>' for p in paragraphs)


class ActiveAnnouncementAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            data = cache.get(CACHE_KEY)
        except Exception:
            data = None

        if data is None:
            announcements = Announcement.objects.filter(is_active=True).order_by('-created_at')
            data = [
                {
                    'id': a.id,
                    'title': a.title,
                    'content': wrap_paragraphs(a.content),
                    'created_at': a.created_at,
                }
                for a in announcements
            ]
            try:
                cache.set(CACHE_KEY, data, 120)
            except Exception:
                pass

        return Response({'code': 200, 'data': data})
