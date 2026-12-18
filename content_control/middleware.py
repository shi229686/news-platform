import json
import logging

logger = logging.getLogger('rmws')

# Fields that may carry user authored text.
CHECK_FIELDS = ('content', 'title', 'text', 'comment', 'reason', 'description')

# Endpoints where a sensitive-word hit should not be reported to the user as a
# hard failure (the moderation queue will catch them anyway).
SKIP_PATHS = ('/admin/',)


class SensitiveWordMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def _payload(self, request):
        content_type = (request.content_type or '').lower()
        if 'json' in content_type:
            try:
                data = json.loads(request.body.decode('utf-8') or '{}')
            except Exception:
                return {}
            return data if isinstance(data, dict) else {}
        if 'form' in content_type or 'urlencoded' in content_type or 'multipart' in content_type:
            return request.POST
        return {}

    def __call__(self, request):
        from django.http import JsonResponse

        if request.method not in ('POST', 'PUT', 'PATCH'):
            return self.get_response(request)

        if any(request.path.startswith(p) for p in SKIP_PATHS):
            return self.get_response(request)

        try:
            data = self._payload(request)
        except Exception:
            data = {}

        payload = ''
        for field in CHECK_FIELDS:
            value = data.get(field) if hasattr(data, 'get') else None
            if isinstance(value, str) and value.strip():
                payload += '\n' + value
        if not payload.strip():
            return self.get_response(request)

        try:
            from .services import load_sensitive_words
            dfa = load_sensitive_words()
        except Exception:
            logger.exception('sensitive word filter unavailable')
            return self.get_response(request)

        if not dfa.root:
            return self.get_response(request)

        hits = dfa.check(payload)
        if hits:
            return JsonResponse({
                'code': 400,
                'message': '内容包含敏感词: ' + ', '.join(hits[:10]),
                'sensitive_words': hits[:10],
            }, status=400)

        return self.get_response(request)
