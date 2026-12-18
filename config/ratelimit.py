"""按 IP 的轻量频率限制（Redis 缓存），用于游客点赞等写操作。"""
import time

from django.core.cache import cache

LIKE_PER_IP_PER_HOUR = 60


def client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return (request.META.get('HTTP_X_REAL_IP')
            or request.META.get('REMOTE_ADDR')
            or '')


def allow_like(request, limit=LIKE_PER_IP_PER_HOUR):
    """每 IP 每小时最多 limit 次点赞；缓存异常时放行。"""
    ip = client_ip(request)
    if not ip:
        return True
    key = 'like:ip:%s:%s' % (ip, int(time.time() // 3600))
    try:
        cache.add(key, 0, 3700)
        return cache.incr(key) <= limit
    except Exception:
        return True
