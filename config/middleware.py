import hashlib

class CacheControlMiddleware:
    """
    Add Cache-Control headers to page responses so browsers can cache
    and revalidate via ETag (304 Not Modified when unchanged).
    Static files handled by nginx, so this only applies to Django views.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if request.method != 'GET' or response.status_code != 200:
            return response

        content_type = response.get('Content-Type', '')
        if 'text/html' not in content_type:
            return response

        if not request.user.is_authenticated:
            response['Cache-Control'] = 'public, max-age=0, must-revalidate'
        else:
            response['Cache-Control'] = 'private, max-age=0, must-revalidate'

        return response


class GuestIdMiddleware:
    """给未登录访客种一个一年期的 guest_id，用于点赞去重。

    只做标识，不涉及登录态；清 Cookie 会换新身份，这是已知取舍。
    """

    COOKIE_NAME = 'guest_id'
    MAX_AGE = 365 * 24 * 3600

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        import uuid

        guest_id = request.COOKIES.get(self.COOKIE_NAME, '')
        created = False
        if len(guest_id) != 32:
            guest_id = uuid.uuid4().hex
            created = True
        request.guest_id = guest_id

        response = self.get_response(request)

        if created and self.COOKIE_NAME not in response.cookies:
            response.set_cookie(
                self.COOKIE_NAME,
                guest_id,
                max_age=self.MAX_AGE,
                httponly=True,
                samesite='Lax',
                secure=request.is_secure(),
            )
        return response
