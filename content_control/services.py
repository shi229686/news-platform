import logging

logger = logging.getLogger('rmws')


def log_operation(user, action_type, target_type, target_id=None, detail=''):
    """Persist an audit trail entry; never let auditing break the request."""
    try:
        from .models import OperationLog
        OperationLog.objects.create(
            user=user if getattr(user, 'is_authenticated', False) else None,
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            detail=(detail or '')[:2000],
        )
    except Exception:  # pragma: no cover - audit must never fail the request
        logger.exception('failed to write OperationLog')

    try:
        from .models import SensitiveWord
        return SensitiveWord  # noqa: F401  (kept for import compatibility)
    except Exception:
        return None


def load_sensitive_words():
    """Load the sensitive word DFA, cached in Redis for 60 seconds."""
    import time
    from django.core.cache import cache
    from .utils import DFAFilter

    cache_key = 'rmws:sensitive:words:v1'
    try:
        words = cache.get(cache_key)
    except Exception:
        words = None

    if words is None:
        from .models import SensitiveWord
        words = list(SensitiveWord.objects.values_list('word', flat=True))
        try:
            cache.set(cache_key, words, 60)
        except Exception:
            pass

    dfa = DFAFilter()
    for word in words:
        dfa.add_word(word)
    return dfa


def invalidate_sensitive_words():
    from django.core.cache import cache
    try:
        cache.delete('rmws:sensitive:words:v1')
    except Exception:
        pass
