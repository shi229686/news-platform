"""Domain services for the news app.

View functions and DRF views all go through these helpers so the rules
(view deduplication, like counters) exist in exactly one place.
"""
import logging

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils import timezone

from .models import Like, News, ViewLog, GuestLike

logger = logging.getLogger('rmws')

VIEW_DEDUPE_TTL = 86400


def get_client_ip(request):
    """Return the real client IP.

    Nginx sets X-Real-IP to $remote_addr. X-Forwarded-For is only a fallback
    and the *last* entry is used, because a client can forge the leading ones.
    """
    real = (request.META.get('HTTP_X_REAL_IP') or '').strip()
    if real:
        return real

    forwarded = request.META.get('HTTP_X_FORWARDED_FOR') or ''
    if forwarded:
        parts = [p.strip() for p in forwarded.split(',') if p.strip()]
        if parts:
            return parts[-1]

    return request.META.get('REMOTE_ADDR') or '0.0.0.0'


def record_view(news, request, user=None):
    """Count one view per visitor/IP per news per day.

    Returns True when a new view was recorded. Duplicate visits are absorbed by
    Redis (shared by all workers) with a database check as the source of truth.
    """
    if user is None:
        request_user = getattr(request, 'user', None)
        user = request_user if getattr(request_user, 'is_authenticated', False) else None

    ip = get_client_ip(request)
    today = timezone.localdate()
    identity = f'u{user.pk}' if user else f'i{ip}'
    dedupe_key = f'rmws:view:{news.pk}:{today}:{identity}'

    is_new = True
    try:
        is_new = cache.add(dedupe_key, 1, VIEW_DEDUPE_TTL)
    except Exception:
        logger.warning('view dedupe cache unavailable', exc_info=True)

    if is_new is False:
        return False

    exists = ViewLog.objects.filter(news=news, viewed_date=today)
    if user:
        exists = exists.filter(Q(user=user) | Q(ip_address=ip))
    else:
        exists = exists.filter(ip_address=ip)
    if exists.exists():
        return False

    try:
        with transaction.atomic():
            ViewLog.objects.create(
                user=user, news=news, ip_address=ip, viewed_date=today)
            News.objects.filter(pk=news.pk).update(view_count=F('view_count') + 1)
        return True
    except IntegrityError:
        # Concurrent request already inserted the same (news, day, user/ip) row.
        return False


def _like_target(user, guest_id):
    if user is not None and getattr(user, 'is_authenticated', False):
        return Like, {'user': user}
    if guest_id:
        return GuestLike, {'guest_id': guest_id}
    return None, None


def toggle_news_like(user, news, guest_id=''):
    """Toggle a like and keep the denormalised counter consistent."""
    model, lookup = _like_target(user, guest_id)
    if model is None:
        raise ValueError('missing like identity')

    with transaction.atomic():
        existing = model.objects.filter(news=news, **lookup).first()
        if existing:
            existing.delete()
            News.objects.filter(pk=news.pk, like_count__gt=0).update(
                like_count=F('like_count') - 1)
            liked = False
        else:
            try:
                with transaction.atomic():
                    model.objects.create(news=news, **lookup)
                News.objects.filter(pk=news.pk).update(
                    like_count=F('like_count') + 1)
                liked = True
            except IntegrityError:
                # Double click: the like already exists.
                liked = True

    news.refresh_from_db(fields=['like_count'])
    return liked, news.like_count


def liked_news_ids(user, news_ids, guest_id=''):
    model, lookup = _like_target(user, guest_id)
    if model is None or not news_ids:
        return set()
    return set(model.objects.filter(news_id__in=news_ids, **lookup)
               .values_list('news_id', flat=True))
