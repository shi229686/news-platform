from rest_framework.permissions import BasePermission


class IsActiveUser(BasePermission):
    message = '账号已被限制，请联系管理员'

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.status in ('banned', 'deleted'):
            self.message = '账号已被封禁或注销' if user.status == 'banned' else '账号已注销'
            return False
        return True


class CanSubmit(BasePermission):
    message = '投稿权限已被禁止'

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.status in ('banned', 'deleted'):
            return False
        if not user.can_submit:
            return False
        return True


class CanInteract(BasePermission):
    message = '操作权限已被限制'

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.status in ('banned', 'deleted'):
            return False
        if user.status == 'muted':
            self.message = '你已被禁言，无法执行此操作'
            return False
        return True


def is_user_blocked(user):
    if not user.is_authenticated:
        return '请先登录'
    if user.status == 'banned':
        return '账号已被封禁'
    if user.status == 'deleted':
        return '账号已注销'
    return None
