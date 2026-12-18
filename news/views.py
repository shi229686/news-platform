import datetime
import logging

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.api import fail, first_error, ok
from config.ratelimit import allow_like
from config.permissions import CanInteract, CanSubmit
from content_control.services import log_operation

from .constants import ERA_CHOICES, ERA_MAP
from .models import (Banner, BrowsingHistory, Category, Collection, News, Tag)
from .serializers import (CategorySerializer, CollectionSerializer,
                          NewsDetailSerializer, NewsListSerializer,
                          NewsSubmitSerializer, ReviewNewsSerializer,
                          TagSerializer)
from .services import liked_news_ids, record_view, toggle_news_like

logger = logging.getLogger('rmws')


def _page_queryset():
    return News.objects.select_related('author').prefetch_related(
        'categories', 'tags', 'collections')


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------
class NewsListAPIView(generics.ListAPIView):
    serializer_class = NewsListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        now = timezone.now()
        queryset = _page_queryset().filter(status=News.StatusChoices.APPROVED).filter(
            Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))

        params = self.request.query_params
        category_id = params.get('category_id')
        tag_id = params.get('tag_id')
        collection_id = params.get('collection_id')
        sort = params.get('sort', 'latest')

        # Filter through the M2M managers. The intermediate model's reverse
        # accessor is newscategory / newstag / newscollection, not
        # news_category_set (which raised FieldError and returned HTTP 500).
        if category_id:
            queryset = queryset.filter(categories__id=category_id)
        if tag_id:
            queryset = queryset.filter(tags__id=tag_id)
        if collection_id:
            queryset = queryset.filter(collections__id=collection_id)

        if sort == 'popular':
            queryset = queryset.order_by('-view_count', '-created_at')
        else:
            queryset = queryset.order_by('-is_pinned', '-created_at')

        return queryset.distinct()


class NewsDetailAPIView(generics.RetrieveAPIView):
    serializer_class = NewsDetailSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        now = timezone.now()
        return _page_queryset().filter(status=News.StatusChoices.APPROVED).filter(
            Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))

    def get_serializer_context(self):
        context = super().get_serializer_context()
        news = getattr(self, '_news', None)
        if news is not None:
            context['liked_ids'] = liked_news_ids(
                self.request.user, [news.pk], getattr(self.request, 'guest_id', ''))
        return context

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        self._news = instance
        try:
            record_view(instance, request)
            instance.refresh_from_db(fields=['view_count'])
        except Exception:
            logger.exception('failed to record view for news %s', instance.pk)
        serializer = self.get_serializer(instance)
        return Response({'code': 200, 'data': serializer.data})


class NewsSubmitAPIView(generics.CreateAPIView):
    queryset = News.objects.all()
    serializer_class = NewsSubmitSerializer
    permission_classes = [permissions.IsAuthenticated, CanSubmit]

    def perform_create(self, serializer):
        is_staff = self.request.user.is_staff
        serializer.save(
            author=self.request.user,
            status=News.StatusChoices.APPROVED if is_staff else News.StatusChoices.PENDING,
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return fail(first_error(serializer.errors) or '请检查输入内容',
                        errors=serializer.errors)

        self.perform_create(serializer)
        news = serializer.instance
        log_operation(request.user, 'create', 'news', news.pk, news.title)
        message = '发布成功' if request.user.is_staff else '投稿成功，等待审核'
        return Response({
            'code': 200,
            'data': {'id': news.id, 'message': message},
        }, status=status.HTTP_201_CREATED)


class NewsEditAPIView(APIView):
    """Let an author fix a rejected (or still pending) submission."""

    permission_classes = [permissions.IsAuthenticated, CanSubmit]

    def post(self, request, pk):
        news = get_object_or_404(News, pk=pk)
        if news.author_id != request.user.pk and not request.user.is_staff:
            return fail('无权修改该资讯', http=403)
        if news.status not in (News.StatusChoices.PENDING, News.StatusChoices.REJECTED):
            return fail('该资讯当前状态不支持修改')

        serializer = NewsSubmitSerializer(news, data=request.data, partial=True)
        if not serializer.is_valid():
            return fail(first_error(serializer.errors) or '请检查输入内容',
                        errors=serializer.errors)

        news = serializer.save(
            status=News.StatusChoices.PENDING,
            reject_reason='',
        )
        log_operation(request.user, 'update', 'news', news.pk, news.title)
        return ok({'id': news.id, 'message': '已重新提交，等待审核'})


class NewsLikeAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        news = News.objects.filter(pk=pk, status=News.StatusChoices.APPROVED).first()
        if not news:
            return fail('资讯不存在', http=404)

        user = request.user
        if user.is_authenticated and getattr(user, 'status', '') in ('banned', 'deleted'):
            return fail('账号已被限制，无法点赞', http=403)
        if not allow_like(request):
            return fail('操作太频繁，请稍后再试', http=429)

        guest_id = getattr(request, 'guest_id', '')
        if not user.is_authenticated and not guest_id:
            return fail('无法识别访客，请开启 Cookie 后重试', http=400)

        liked, like_count = toggle_news_like(user, news, guest_id)
        return ok({'liked': liked, 'like_count': like_count})


class TagListAPIView(generics.ListAPIView):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class CategoryListAPIView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None


class CollectionListAPIView(generics.ListAPIView):
    queryset = Collection.objects.all()
    serializer_class = CollectionSerializer
    permission_classes = [AllowAny]
    pagination_class = None


# ---------------------------------------------------------------------------
# HTML views
# ---------------------------------------------------------------------------
def _decorate_card(news):
    """Attach the derived presentation fields used by the reader cards."""
    from html import unescape
    from content_control.sanitizer import strip_html
    text = ' '.join(unescape(strip_html(news.content or '')).split())
    news.excerpt_text = text[:90] + ('…' if len(text) > 90 else '')
    news.read_minutes = max(1, int(round(len(text) / 400)))
    cats = list(news.categories.all())
    news.first_cat = cats[0].name if cats else ''
    news.initial = news.author.username[:1].upper() if news.author_id else '?'
    return news


def index_view(request):
    sort = request.GET.get('sort', 'latest')
    now = timezone.now()
    visible = (News.objects.filter(status=News.StatusChoices.APPROVED)
               .filter(Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))
               .select_related('author').prefetch_related('categories'))

    # Hero 轮播：全部「置顶」文章（按发布时间倒序，最多 4 条）；没有置顶则取最新一篇。
    hero_slides = list(visible.filter(is_pinned=True).order_by('-created_at')[:4])
    if not hero_slides:
        first = visible.order_by('-created_at').first()
        if first:
            hero_slides = [first]
    for _h in hero_slides:
        _decorate_card(_h)
    hero = hero_slides[0] if hero_slides else None

    # 今日推荐：「热门」优先（is_hot），不足 3 条按最新补齐（不重复 Hero 里的文章）。
    picked_ids = {h.pk for h in hero_slides}
    recommends = []
    for qs in (visible.filter(is_hot=True).order_by('-created_at'),
               visible.order_by('-created_at')):
        for n in qs[:20]:
            if n.pk in picked_ids:
                continue
            picked_ids.add(n.pk)
            recommends.append(_decorate_card(n))
            if len(recommends) == 3:
                break
        if len(recommends) == 3:
            break

    if sort == 'popular':
        latest_list = list(visible.order_by('-view_count', '-created_at')[:8])
    else:
        latest_list = list(visible.order_by('-created_at')[:8])
    for n in latest_list:
        _decorate_card(n)

    hot_rank = list(visible.order_by('-view_count', '-created_at')[:5])
    for n in hot_rank:
        _decorate_card(n)

    from library.models import Book
    featured_books = list(Book.objects.filter(is_published=True, is_featured=True)
                          .order_by('sort_order', '-created_at')[:3])

    context = {
        'hero': hero,
        'hero_slides': hero_slides,
        'recommends': recommends,
        'latest_list': latest_list,
        'hot_rank': hot_rank,
        'featured_books': featured_books,
        'banners': Banner.objects.filter(is_active=True).order_by('sort_order', '-created_at'),
        'sort': sort,
    }
    return render(request, 'pages/index.html', context)


def news_detail_view(request, news_id):
    news = get_object_or_404(News, pk=news_id, status=News.StatusChoices.APPROVED)

    try:
        record_view(news, request)
        news.refresh_from_db(fields=['view_count'])
    except Exception:
        logger.exception('failed to record view for news %s', news_id)

    if request.user.is_authenticated:
        try:
            BrowsingHistory.objects.update_or_create(user=request.user, news=news)
            keep_ids = list(BrowsingHistory.objects.filter(user=request.user)
                            .order_by('-viewed_at').values_list('id', flat=True)[:50])
            BrowsingHistory.objects.filter(user=request.user).exclude(
                id__in=keep_ids).delete()
        except Exception:
            logger.exception('failed to update browsing history')

    related_news = (News.objects.filter(
        status=News.StatusChoices.APPROVED,
        categories__in=news.categories.all())
        .exclude(pk=news.pk).distinct().only(
            'id', 'title', 'cover_image').order_by('-created_at')[:6])

    comments = (news.comments.filter(status='approved', parent__isnull=True)
                .select_related('user')
                .prefetch_related('replies__user')
                .order_by('-created_at'))

    is_liked = bool(liked_news_ids(
        request.user, [news.pk], getattr(request, 'guest_id', '')))

    context = {
        'news': news,
        'related_news': related_news,
        'category_names': list(news.categories.values_list('name', flat=True)),
        'tag_list': list(news.tags.values('id', 'name')),
        'comments': comments,
        'is_liked': is_liked,
    }
    return render(request, 'pages/news_detail.html', context)


def category_view(request, category_id):
    # No dedicated template exists; the unified list page supports the filter.
    get_object_or_404(Category, pk=category_id)
    return redirect('/all-news/?category=%s' % category_id)


def collection_view(request, collection_id):
    get_object_or_404(Collection, pk=collection_id)
    return redirect('/all-news/?collection=%s' % collection_id)


def tag_view(request, tag_id):
    get_object_or_404(Tag, pk=tag_id)
    return redirect('/all-news/?tag=%s' % tag_id)


def _submit_context():
    return {
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'collections': Collection.objects.all(),
        'eras': ERA_CHOICES,
    }


def submit_view(request):
    if not request.user.is_authenticated:
        return redirect('/login/?next=/submit/')
    return render(request, 'pages/submit.html', _submit_context())


def edit_submit_view(request, news_id):
    if not request.user.is_authenticated:
        return redirect('/login/?next=/user/posts/%s/edit/' % news_id)

    news = get_object_or_404(News, pk=news_id)
    if news.author_id != request.user.pk and not request.user.is_staff:
        return redirect('/user/posts/')
    if news.status not in (News.StatusChoices.PENDING, News.StatusChoices.REJECTED):
        return redirect('/user/posts/')

    context = _submit_context()
    context['edit_news'] = {
        'id': news.pk,
        'title': news.title,
        'content': news.content,
        'cover_image': news.cover_image,
        'video_url': news.video_url,
        'scheduled_at': news.scheduled_at.isoformat() if news.scheduled_at else '',
        'category_ids': list(news.categories.values_list('id', flat=True)),
        'tag_ids': list(news.tags.values_list('id', flat=True)),
        'collection_ids': list(news.collections.values_list('id', flat=True)),
        'event_period': news.event_period,
        'event_year': news.event_year,
        'reject_reason': news.reject_reason,
    }
    return render(request, 'pages/submit.html', context)


def all_news_view(request):
    now = timezone.now()
    qs = News.objects.filter(status=News.StatusChoices.APPROVED).filter(
        Q(scheduled_at__isnull=True) | Q(scheduled_at__lte=now))

    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q))

    category_id = request.GET.get('category')
    if category_id:
        qs = qs.filter(categories__id=category_id)

    tag_id = request.GET.get('tag')
    if tag_id:
        qs = qs.filter(tags__id=tag_id)

    collection_id = request.GET.get('collection')
    if collection_id:
        qs = qs.filter(collections__id=collection_id)

    period = request.GET.get('period')
    if period and period in ERA_MAP:
        qs = qs.filter(event_period=period)

    sort = request.GET.get('sort', 'latest')
    if sort not in ('latest', 'popular'):
        sort = 'latest'
    order = request.GET.get('order') or 'desc'
    if order not in ('asc', 'desc'):
        order = 'desc'
    sign = '' if order == 'asc' else '-'
    if sort == 'popular':
        qs = qs.order_by(sign + 'view_count', '-created_at')
    else:
        qs = qs.order_by(sign + 'created_at', sign + 'pk')

    qs = qs.select_related('author').prefetch_related('categories').distinct()

    page_obj = Paginator(qs, 15).get_page(request.GET.get('page', 1))
    news_list = list(page_obj.object_list)
    for _n in news_list:
        _decorate_card(_n)

    context = {
        'page_obj': page_obj,
        'news_list': news_list,
        'categories': Category.objects.all(),
        'tags': Tag.objects.all(),
        'collections': Collection.objects.all(),
        'eras': ERA_CHOICES,
        'active_filters': {
            'q': q,
            'category': category_id,
            'tag': tag_id,
            'collection': collection_id,
            'period': period,
            'sort': sort,
            'order': order,
        },
    }
    return render(request, 'pages/all_news.html', context)


def review_view(request):
    if not request.user.is_staff:
        return redirect('/login/?next=/review/')
    return render(request, 'pages/review.html')


class ReviewNewsListAPIView(generics.ListAPIView):
    serializer_class = ReviewNewsSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        return (News.objects.filter(status=News.StatusChoices.PENDING)
                .select_related('author')
                .prefetch_related('categories', 'tags')
                .order_by('-created_at'))


class ReviewNewsActionAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        from django.db import transaction
        from interaction.models import Notification

        news = News.objects.filter(pk=pk, status=News.StatusChoices.PENDING).first()
        if not news:
            return fail('资讯不存在或已处理', http=404)

        action = request.data.get('action')
        if action not in ('approve', 'reject'):
            return fail('无效操作')

        with transaction.atomic():
            if action == 'approve':
                news.status = News.StatusChoices.APPROVED
                news.reject_reason = ''
                news.save(update_fields=['status', 'reject_reason'])
                Notification.objects.create(
                    user=news.author,
                    type='news_review_result',
                    title='投稿审核通过',
                    content='你的投稿《%s》已通过审核' % news.title,
                )
            else:
                reason = (request.data.get('reason') or '').strip()
                news.status = News.StatusChoices.REJECTED
                news.reject_reason = reason
                news.save(update_fields=['status', 'reject_reason'])
                reason_text = ('，原因：%s' % reason) if reason else ''
                Notification.objects.create(
                    user=news.author,
                    type='news_review_result',
                    title='投稿已被驳回',
                    content='你的投稿《%s》已被驳回%s' % (news.title, reason_text),
                )

        log_operation(
            request.user,
            'approve' if action == 'approve' else 'reject',
            'news', news.pk, news.title,
        )
        return ok({'message': '操作成功'})
