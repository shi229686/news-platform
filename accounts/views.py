import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from config.api import fail, first_error, ok
from config.permissions import IsActiveUser, is_user_blocked
from config.throttles import (CodeRateThrottle, LoginRateThrottle,
                              PasswordResetRateThrottle, RegisterRateThrottle)

from .models import EmailVerificationCode, User
from .serializers import (LoginSerializer, RegisterSerializer,
                          UserProfileSerializer, UserSerializer,
                          check_password_strength)

logger = logging.getLogger('rmws')


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def client_ip(request):
    from news.services import get_client_ip
    return get_client_ip(request)


def rate_ok(scope, ident, limit, window):
    """Simple fixed-window counter. Fails open if the cache is unavailable."""
    key = f'rmws:rl:{scope}:{ident}'
    try:
        if cache.add(key, 1, window):
            return True
        try:
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, window)
            return True
        return count <= limit
    except Exception:
        return True


def send_code_email(email, subject, message):
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email],
                  fail_silently=False)
        return True
    except Exception:
        logger.exception('verification mail to %s failed', email)
        return False


def safe_next_url(request, default='/'):
    nxt = request.GET.get('next') or request.POST.get('next') or ''
    if nxt and url_has_allowed_host_and_scheme(
            nxt, allowed_hosts={request.get_host()},
            require_https=request.is_secure()):
        return nxt
    return default


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token), str(refresh)


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RegisterRateThrottle])
def register_api(request):
    if not rate_ok('register', client_ip(request), 10, 3600):
        return fail('注册过于频繁，请稍后再试', http=429)

    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return fail(first_error(serializer.errors) or '注册失败', errors=serializer.errors)

    user = serializer.save()
    access, refresh = _issue_tokens(user)
    return Response({
        'code': 200,
        'data': {'user_id': user.id, 'token': access, 'refresh': refresh},
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def login_api(request):
    if not rate_ok('login', client_ip(request), 20, 300):
        return fail('登录尝试过于频繁，请 5 分钟后再试', http=429)

    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return fail(first_error(serializer.errors) or '登录失败', errors=serializer.errors)

    user = serializer.validated_data['user']
    access, refresh = _issue_tokens(user)
    return ok({
        'token': access,
        'refresh': refresh,
        'user': UserSerializer(user).data,
    })


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated, IsActiveUser])
def user_profile_api(request):
    if request.method == 'GET':
        return ok(UserSerializer(request.user).data)

    serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
    if not serializer.is_valid():
        return fail(first_error(serializer.errors) or '资料更新失败',
                    errors=serializer.errors)
    serializer.save()
    return ok(UserSerializer(request.user).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsActiveUser])
def change_password_api(request):
    user = request.user
    old_password = request.data.get('old_password', '')
    new_password = request.data.get('new_password', '')
    new_password2 = request.data.get('new_password2', '')

    if not user.check_password(old_password):
        return fail('原密码错误')
    if new_password != new_password2:
        return fail('两次新密码输入不一致')
    if not rate_ok('pwd', user.pk, 10, 3600):
        return fail('操作过于频繁，请稍后再试', http=429)

    try:
        check_password_strength(new_password, user)
    except Exception as exc:
        detail = getattr(exc, 'detail', None) or [str(exc)]
        return fail(detail[0] if isinstance(detail, list) else str(detail))

    user.set_password(new_password)
    user.save(update_fields=['password'])
    update_session_auth_hash(request, user)
    return ok(message='密码修改成功')


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([CodeRateThrottle])
def send_verification_code_api(request):
    email = (request.data.get('email') or '').strip().lower()
    if not email:
        return fail('请输入邮箱')

    ip = client_ip(request)
    if not rate_ok('code-ip', ip, 10, 3600):
        return fail('获取验证码过于频繁，请稍后再试', http=429)
    if not rate_ok('code-mail', email, 1, 60):
        return fail('验证码已发送，请 60 秒后再试', http=429)

    existing = User.objects.filter(email__iexact=email).first()
    if existing:
        if existing.status == 'banned':
            return fail('该邮箱对应账号已被封禁')
        if existing.status == 'deleted':
            return fail('该邮箱对应账号已注销')
        return fail('该邮箱已被注册')

    record = EmailVerificationCode.create_for_email(email)
    sent = send_code_email(
        email,
        f'{settings.SITE_NAME} - 邮箱验证码',
        f'您的验证码是：{record.code}，有效期 5 分钟。如非本人操作请忽略。',
    )
    if not sent:
        return fail('邮件发送失败，请稍后重试', http=503)
    return ok({'message': '验证码已发送'})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([CodeRateThrottle])
def send_reset_code_api(request):
    email = (request.data.get('email') or '').strip().lower()
    if not email:
        return fail('请输入邮箱')

    ip = client_ip(request)
    if not rate_ok('code-ip', ip, 10, 3600):
        return fail('获取验证码过于频繁，请稍后再试', http=429)
    if not rate_ok('code-mail', email, 1, 60):
        return fail('验证码已发送，请 60 秒后再试', http=429)

    user = User.objects.filter(email__iexact=email).first()
    # Do not disclose whether an account exists.
    if user and user.status == 'banned':
        return fail('该账号已被封禁，无法找回密码')
    if user and user.status == 'deleted':
        return fail('该账号已注销，无法找回密码')

    if user:
        record = EmailVerificationCode.create_for_email(email)
        send_code_email(
            email,
            f'{settings.SITE_NAME} - 找回密码',
            f'您的验证码是：{record.code}，有效期 5 分钟。如非本人操作请忽略。',
        )
    return ok({'message': '如果该邮箱已注册，验证码已发送'})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([PasswordResetRateThrottle])
def reset_password_api(request):
    email = (request.data.get('email') or '').strip().lower()
    code = (request.data.get('code') or '').strip()
    new_password = request.data.get('new_password') or ''

    if not email or not code or not new_password:
        return fail('请填写完整信息')

    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return fail('验证码无效或已过期')
    if user.status == 'banned':
        return fail('该账号已被封禁')
    if user.status == 'deleted':
        return fail('该账号已注销')

    ok_code, message = EmailVerificationCode.consume(email, code)
    if not ok_code:
        return fail(message)

    try:
        check_password_strength(new_password, user)
    except Exception as exc:
        detail = getattr(exc, 'detail', None) or [str(exc)]
        return fail(detail[0] if isinstance(detail, list) else str(detail))

    user.set_password(new_password)
    user.save(update_fields=['password'])
    return ok({'message': '密码重置成功，请使用新密码登录'})


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsActiveUser])
@throttle_classes([CodeRateThrottle])
def send_change_email_code_api(request):
    new_email = (request.data.get('email') or '').strip().lower()
    if not new_email:
        return fail('请输入新邮箱')
    if not rate_ok('code-mail', new_email, 1, 60):
        return fail('验证码已发送，请 60 秒后再试', http=429)
    if User.objects.filter(email__iexact=new_email).exists():
        return fail('该邮箱已被注册')

    record = EmailVerificationCode.create_for_email(new_email)
    sent = send_code_email(
        new_email,
        f'{settings.SITE_NAME} - 更换邮箱验证',
        f'您的验证码是：{record.code}，有效期 5 分钟。如非本人操作请忽略。',
    )
    if not sent:
        return fail('邮件发送失败，请稍后重试', http=503)
    return ok({'message': '验证码已发送'})


# ---------------------------------------------------------------------------
# HTML views
# ---------------------------------------------------------------------------
def login_view(request):
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''

        if not rate_ok('login-html', client_ip(request), 20, 300):
            messages.error(request, '登录尝试过于频繁，请 5 分钟后再试')
            return render(request, 'pages/login.html', status=429)

        user = None
        if '@' in username:
            user_obj = User.objects.filter(email__iexact=username).first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)
        else:
            user = authenticate(request, username=username, password=password)

        if user:
            if user.status == 'banned':
                messages.error(request, '账号已被封禁')
            elif user.status == 'deleted':
                messages.error(request, '账号已注销')
            else:
                login(request, user)
                return redirect(safe_next_url(request))
        else:
            messages.error(request, '用户名/邮箱或密码错误')
    return render(request, 'pages/login.html', {'next': request.GET.get('next', '')})


def register_view(request):
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        email = (request.POST.get('email') or '').strip().lower()
        password = request.POST.get('password') or ''
        password2 = request.POST.get('password2') or ''
        code = (request.POST.get('code') or '').strip()

        if not username:
            messages.error(request, '请输入用户名')
        elif not email:
            messages.error(request, '请输入邮箱')
        elif not code:
            messages.error(request, '请输入邮箱验证码')
        elif password != password2:
            messages.error(request, '两次密码输入不一致')
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, '用户名已存在')
        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, '该邮箱已被注册')
        else:
            ok_code, err = EmailVerificationCode.consume(email, code)
            if not ok_code:
                messages.error(request, err)
            else:
                try:
                    check_password_strength(password)
                except Exception as exc:
                    detail = getattr(exc, 'detail', None) or [str(exc)]
                    messages.error(request, detail[0] if isinstance(detail, list) else str(detail))
                else:
                    user = User.objects.create_user(
                        username=username, email=email, password=password)
                    login(request, user)
                    messages.success(request, '注册成功')
                    return redirect('/')
    return render(request, 'pages/register.html')


def logout_view(request):
    logout(request)
    return redirect('/')


def forgot_password_view(request):
    return render(request, 'pages/forgot_password.html')


@login_required
def profile_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')

    if request.method == 'POST':
        user = request.user
        new_email = (request.POST.get('email') or '').strip().lower()
        code = (request.POST.get('email_code') or '').strip()

        if new_email and new_email != (user.email or '').lower():
            if not code:
                messages.error(request, '请输入新邮箱验证码')
                return redirect('/user/profile/')
            if User.objects.filter(email__iexact=new_email).exists():
                messages.error(request, '该邮箱已被注册')
                return redirect('/user/profile/')
            ok_code, err = EmailVerificationCode.consume(new_email, code)
            if not ok_code:
                messages.error(request, err)
                return redirect('/user/profile/')
            user.email = new_email

        avatar = (request.POST.get('avatar') or '').strip()
        if avatar and not avatar.lower().startswith(('http://', 'https://')):
            messages.error(request, '头像地址必须是 http(s) 链接')
            return redirect('/user/profile/')
        user.avatar = avatar
        user.save()
        messages.success(request, '资料更新成功')
        return redirect('/user/profile/')

    return render(request, 'pages/user/profile.html')


@login_required
def my_posts_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')
    from news.models import News
    posts = News.objects.filter(author=request.user).order_by('-created_at')
    return render(request, 'pages/user/posts.html', {'posts': posts})


@login_required
def my_comments_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')
    from interaction.models import Comment
    comments = (Comment.objects.filter(user=request.user)
                .select_related('news').order_by('-created_at'))
    return render(request, 'pages/user/comments.html', {'comments': comments})


@login_required
def my_reports_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')
    from interaction.models import Report
    reports = (Report.objects.filter(reporter=request.user)
               .select_related('handler').order_by('-created_at'))
    return render(request, 'pages/user/reports.html', {'reports': reports})


@login_required
def history_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')
    from news.models import BrowsingHistory

    if request.method == 'POST' and request.POST.get('action') == 'clear':
        BrowsingHistory.objects.filter(user=request.user).delete()
        messages.success(request, '浏览历史已清空')
        return redirect('/user/history/')
    if request.method == 'POST' and request.POST.get('action') == 'delete':
        history_id = request.POST.get('history_id')
        BrowsingHistory.objects.filter(id=history_id, user=request.user).delete()
        messages.success(request, '删除成功')
        return redirect('/user/history/')

    history = (BrowsingHistory.objects.filter(user=request.user)
               .select_related('news').order_by('-viewed_at'))
    return render(request, 'pages/user/history.html', {'history_list': history})


@login_required
def notifications_view(request):
    blocked = is_user_blocked(request.user)
    if blocked:
        messages.error(request, blocked)
        return redirect('/')
    from interaction.models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:200]
    result = render(request, 'pages/user/notifications.html', {'notifications': notifications})
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return result
