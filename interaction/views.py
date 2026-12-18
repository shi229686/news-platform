import logging

from django.db.models import Q
from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.api import fail, first_error, ok
from config.permissions import CanInteract, IsActiveUser
from content_control.services import log_operation
from news.models import News

from .models import Comment, Notification, Report
from .serializers import CommentSerializer, ReportSerializer, ReviewCommentSerializer
from .services import liked_comment_ids, toggle_comment_like

logger = logging.getLogger('rmws')

FORUM_PAGE_SIZE = 20


class CommentListAPIView(generics.ListAPIView):
    serializer_class = CommentSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        news_id = self.request.query_params.get('news_id')
        sort = self.request.query_params.get('sort', 'latest')
        queryset = (Comment.objects.filter(status=Comment.StatusChoices.APPROVED)
                    .select_related('user')
                    .prefetch_related('replies__user'))
        if news_id:
            queryset = queryset.filter(news_id=news_id, parent__isnull=True)
        else:
            queryset = queryset.filter(news__isnull=True, parent__isnull=True)

        if sort == 'hot':
            queryset = queryset.order_by('-is_pinned', '-like_count', '-created_at')
        else:
            queryset = queryset.order_by('-is_pinned', '-created_at')
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        # Forum listing is paginated now; the page parameter is optional so old
        # callers keep working (but are capped to avoid dumping the whole table).
        page_number = request.query_params.get('page')
        total = queryset.count()
        if page_number:
            try:
                page_number = max(1, int(page_number))
            except (TypeError, ValueError):
                page_number = 1
            start = (page_number - 1) * FORUM_PAGE_SIZE
            items = list(queryset[start:start + FORUM_PAGE_SIZE])
            has_next = start + FORUM_PAGE_SIZE < total
        else:
            # Legacy callers get the newest 500 without paging; the ?page=
            # parameter is available for the load-more UI.
            items = list(queryset[:500])
            has_next = total > len(items)

        serializer = CommentSerializer(
            items, many=True,
            context={'request': request, 'liked_ids': liked_comment_ids(
                request.user, items, getattr(request, 'guest_id', ''))},
        )
        return Response({
            'code': 200,
            'data': {
                'comments': serializer.data,
                'is_staff': request.user.is_staff if request.user.is_authenticated else False,
                'total': total,
                'has_next': has_next,
            },
        })


class CommentCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveUser]

    def post(self, request):
        user = request.user
        if user.status == 'muted':
            return fail('你已被禁言，无法发表评论', http=403)
        if not user.can_comment:
            return fail('评论权限已被禁止', http=403)

        content = (request.data.get('content') or '').strip()
        if not content:
            return fail('评论内容不能为空')
        if len(content) > 2000:
            return fail('评论内容过长')

        news_id = request.data.get('news_id') or None
        parent_id = request.data.get('parent_id') or None

        news = None
        if news_id:
            news = News.objects.filter(pk=news_id).first()
            if not news:
                return fail('资讯不存在', http=404)

        parent = None
        if parent_id:
            parent = Comment.objects.filter(pk=parent_id).first()
            if not parent:
                return fail('父评论不存在', http=404)
            if parent.news_id != (news.pk if news else None):
                return fail('无法回复不同主题下的评论')
            # Replies inherit the thread's subject.
            news = parent.news

        comment = Comment.objects.create(
            content=content,
            user=user,
            news=news,
            parent=parent,
            status=(Comment.StatusChoices.APPROVED if user.is_staff
                    else Comment.StatusChoices.PENDING),
        )

        if parent and parent.user_id != user.pk:
            try:
                context_text = ('在资讯《%s》' % parent.news.title) if parent.news else '在留言广场'
                Notification.objects.create(
                    user=parent.user,
                    type='reply',
                    title='有人回复了你的评论',
                    content='%s %s回复了你：%s' % (user.username, context_text, content[:100]),
                )
            except Exception:
                logger.exception('failed to create reply notification')

        if user.is_staff:
            message = '评论已发布'
            comment_data = {
                'id': comment.pk,
                'content': comment.content,
                'user_name': user.username,
                'is_staff': True,
                'avatar': user.avatar or '',
                'like_count': 0,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
            }
        else:
            message = '评论已提交，等待审核'
            comment_data = {'id': comment.pk}

        return ok({'id': comment.pk, 'message': message, 'comment': comment_data})


class LikeAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        from config.ratelimit import allow_like

        target_type = request.data.get('target_type')
        target_id = request.data.get('target_id')
        user = request.user

        if user.is_authenticated and getattr(user, 'status', '') in ('banned', 'deleted'):
            return fail('账号已被限制，无法点赞', http=403)
        if not allow_like(request):
            return fail('操作太频繁，请稍后再试', http=429)

        guest_id = getattr(request, 'guest_id', '')
        if not user.is_authenticated and not guest_id:
            return fail('无法识别访客，请开启 Cookie 后重试', http=400)

        if target_type == 'news':
            from news.services import toggle_news_like
            news = News.objects.filter(pk=target_id).first()
            if not news:
                return fail('资讯不存在', http=404)
            liked, like_count = toggle_news_like(user, news, guest_id)
            return ok({'liked': liked, 'like_count': like_count})

        if target_type == 'comment':
            comment = Comment.objects.filter(pk=target_id).first()
            if not comment:
                return fail('评论不存在', http=404)
            liked, like_count = toggle_comment_like(user, comment, guest_id)
            return ok({'liked': liked, 'like_count': like_count})

        return fail('无效的目标类型')


class ReportCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, CanInteract]

    def post(self, request):
        serializer = ReportSerializer(data=request.data)
        if not serializer.is_valid():
            return fail(first_error(serializer.errors) or '举报失败',
                        errors=serializer.errors)

        # One open report per user per target.
        data = serializer.validated_data
        duplicated = Report.objects.filter(
            reporter=request.user,
            target_type=data['target_type'],
            target_id=data['target_id'],
            status=Report.StatusChoices.PENDING,
        ).exists()
        if duplicated:
            return fail('你已举报过该内容，请等待处理')

        report = serializer.save(reporter=request.user)
        log_operation(request.user, 'create', 'report', report.pk,
                      '%s#%s' % (data['target_type'], data['target_id']))
        return ok({'message': '举报已提交'})


class ViewLogCreateAPIView(APIView):
    """Fallback endpoint used by the detail page; deduplicated server side."""

    permission_classes = [AllowAny]

    def post(self, request):
        from news.services import record_view

        news_id = request.data.get('news_id')
        if not news_id:
            return fail('缺少news_id')

        news = News.objects.filter(pk=news_id).first()
        if not news:
            return fail('资讯不存在', http=404)

        created = record_view(news, request)
        news.refresh_from_db(fields=['view_count'])
        return ok({'recorded': created, 'view_count': news.view_count})


def forum_view(request):
    return render(request, 'pages/forum.html')


class CommentDeleteAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveUser]

    def post(self, request, pk):
        comment = Comment.objects.filter(pk=pk).first()
        if not comment:
            return fail('评论不存在', http=404)
        if not request.user.is_staff and comment.user_id != request.user.pk:
            return fail('无权限删除该评论', http=403)
        target_id = comment.pk
        comment.delete()
        log_operation(request.user, 'delete', 'comment', target_id, '')
        return ok({'message': '评论已删除'})


class CommentTogglePinAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        comment = Comment.objects.filter(pk=pk, news__isnull=True).first()
        if not comment:
            return fail('评论不存在', http=404)
        comment.is_pinned = not comment.is_pinned
        comment.save(update_fields=['is_pinned'])
        log_operation(request.user, 'update', 'comment', comment.pk,
                      '置顶' if comment.is_pinned else '取消置顶')
        return ok({'is_pinned': comment.is_pinned,
                   'message': '已置顶' if comment.is_pinned else '已取消置顶'})


class ReviewCommentListAPIView(generics.ListAPIView):
    serializer_class = ReviewCommentSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        return (Comment.objects.filter(status=Comment.StatusChoices.PENDING)
                .select_related('user', 'news')
                .order_by('-created_at'))


class ReviewCommentActionAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        from django.db import transaction

        comment = Comment.objects.filter(
            pk=pk, status=Comment.StatusChoices.PENDING).first()
        if not comment:
            return fail('评论不存在或已处理', http=404)

        action = request.data.get('action')
        reason = (request.data.get('reason') or '').strip()
        if action not in ('approve', 'reject'):
            return fail('无效操作')

        with transaction.atomic():
            if action == 'approve':
                comment.status = Comment.StatusChoices.APPROVED
                comment.reject_reason = ''
                comment.save(update_fields=['status', 'reject_reason'])
                Notification.objects.create(
                    user=comment.user,
                    type='comment_review_result',
                    title='评论审核通过',
                    content=('你在资讯《%s》下的评论已通过审核' % comment.news.title)
                    if comment.news else '你在留言广场的评论已通过审核',
                )
            else:
                comment.status = Comment.StatusChoices.REJECTED
                comment.reject_reason = reason
                comment.save(update_fields=['status', 'reject_reason'])
                reason_text = ('，原因：%s' % reason) if reason else ''
                Notification.objects.create(
                    user=comment.user,
                    type='comment_review_result',
                    title='评论已被驳回',
                    content=(('你在资讯《%s》下的评论已被驳回%s' % (comment.news.title, reason_text))
                             if comment.news
                             else ('你在留言广场的评论已被驳回%s' % reason_text)),
                )

        log_operation(request.user,
                      'approve' if action == 'approve' else 'reject',
                      'comment', comment.pk, comment.content[:100])
        return ok({'message': '操作成功'})


class UnreadNotificationCountAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user.is_authenticated:
            return ok({'count': 0})
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return ok({'count': count})
