import re

from django.conf import settings
from django.core.cache import cache
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from django.utils.html import escape

from announcement.models import Announcement

ANNOUNCEMENT_CACHE_KEY = 'rmws:announcement:ctx:v2'
DASHBOARD_CACHE_KEY = 'rmws:dashboard:v2'


def site_info(request):
    return {
        'SITE_NAME': settings.SITE_NAME,
        'SITE_DESCRIPTION': settings.SITE_DESCRIPTION,
        'ICP_BEIAN': settings.ICP_BEIAN,
        'POLICE_BEIAN': settings.POLICE_BEIAN,
    }


def _wrap_paragraphs(content):
    if not content:
        return ''
    cleaned = re.sub(r'</?p[^>]*>', '', content)
    lines = re.split(r'\r?\n', cleaned.strip())
    paragraphs = [escape(line.strip()) for line in lines if line.strip()]
    return '\n'.join('<p>' + p + '</p>' for p in paragraphs)


def dashboard_stats(request):
    if not request.path.startswith('/admin/'):
        return {}

    try:
        stats = cache.get(DASHBOARD_CACHE_KEY)
    except Exception:
        stats = None
    if stats is not None:
        return {'dashboard_stats': stats}

    from news.models import News
    from interaction.models import Comment
    from django.contrib.auth import get_user_model

    User = get_user_model()
    now = timezone.localtime()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timezone.timedelta(days=1)

    stats = {
        'today_news': News.objects.filter(created_at__gte=today_start, created_at__lt=today_end).count(),
        'pending_news': News.objects.filter(status='pending').count(),
        'total_users': User.objects.count(),
        'today_comments': Comment.objects.filter(created_at__gte=today_start, created_at__lt=today_end).count(),
        'total_views': News.objects.aggregate(total=Sum('view_count'))['total'] or 0,
    }
    try:
        cache.set(DASHBOARD_CACHE_KEY, stats, 60)
    except Exception:
        pass
    return {'dashboard_stats': stats}


def announcement_processor(request):
    try:
        cached = cache.get(ANNOUNCEMENT_CACHE_KEY)
    except Exception:
        cached = None
    if cached is not None:
        return cached

    announcements = list(Announcement.objects.filter(is_active=True).order_by('-created_at'))
    for item in announcements:
        item.content = _wrap_paragraphs(item.content)

    result = {
        'global_announcement': announcements[0] if announcements else None,
        'announcements': announcements,
    }
    try:
        cache.set(ANNOUNCEMENT_CACHE_KEY, result, 120)
    except Exception:
        pass
    return result
