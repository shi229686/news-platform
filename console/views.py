"""运营控制台（方案 B）：独立于 Django admin 的管理界面。

同一个设计语言（tokens / 组件），按「今天要处理什么」组织。
所有操作都落回现有的模型与业务 API，不新增数据表。
"""
import datetime
import json
from functools import wraps
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from content_control.models import OperationLog
from content_control.sanitizer import sanitize_html
from content_control.services import log_operation
from interaction.models import Comment, Notification, Report
from library.models import Book
from news.models import Category, Collection, News, Tag, ViewLog
from news.serializers import NewsSubmitSerializer

User = get_user_model()

AVATAR_COLORS = ['#2563eb', '#0f766e', '#b45309', '#7c3aed',
                 '#0284c7', '#db2777', '#16a34a', '#dc2626']
STATUS_META = {
    'pending': ('待审', 'warn'),
    'approved': ('已通过', 'ok'),
    'rejected': ('已驳回', 'bad'),
    'offline': ('已下线', 'gray'),
}


def staff_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('/login/?next=' + quote(request.get_full_path()))
        if not request.user.is_staff:
            raise Http404
        return view(request, *args, **kwargs)
    return wrapper


def _ago(dt):
    if not dt:
        return ''
    seconds = (timezone.now() - dt).total_seconds()
    if seconds < 60:
        return '刚刚'
    if seconds < 3600:
        return '%d 分钟前' % (seconds // 60)
    if seconds < 86400:
        return '%d 小时前' % (seconds // 3600)
    if seconds < 86400 * 30:
        return '%d 天前' % (seconds // 86400)
    return timezone.localtime(dt).strftime('%Y-%m-%d')


def _color(name):
    return AVATAR_COLORS[sum(ord(c) for c in (name or '')) % len(AVATAR_COLORS)]


def _initial(name):
    return (name or '?')[:1].upper()


def _pending_counts():
    return {
        'news': News.objects.filter(status='pending').count(),
        'comments': Comment.objects.filter(status='pending').count(),
        'reports': Report.objects.filter(status='pending').count(),
    }


def _base_context():
    counts = _pending_counts()
    return {'pending_counts': counts, 'pending_total': sum(counts.values())}


def _first_cat(news):
    try:
        return news.categories.all()[0].name
    except Exception:
        return '未分类'


# ---------------------------------------------------------------------------
# 概览
# ---------------------------------------------------------------------------
@staff_required
def overview(request):
    now = timezone.now()
    week_ago = now - datetime.timedelta(days=7)
    two_weeks_ago = now - datetime.timedelta(days=14)

    cur_pub = News.objects.filter(status='approved', created_at__gte=week_ago).count()
    prev_pub = News.objects.filter(status='approved', created_at__gte=two_weeks_ago,
                                   created_at__lt=week_ago).count()
    cur_views = ViewLog.objects.filter(created_at__gte=week_ago).count()
    prev_views = ViewLog.objects.filter(created_at__gte=two_weeks_ago,
                                        created_at__lt=week_ago).count()
    cur_users = User.objects.filter(date_joined__gte=week_ago).count()
    prev_users = User.objects.filter(date_joined__gte=two_weeks_ago,
                                     date_joined__lt=week_ago).count()

    def delta(cur, prev):
        if prev == 0:
            return ('+%d' % cur) if cur else ''
        return '%+d%%' % round((cur - prev) * 100 / prev)

    today = timezone.localdate()
    days = []
    for i in range(6, -1, -1):
        day = today - datetime.timedelta(days=i)
        start = timezone.make_aware(datetime.datetime.combine(day, datetime.time.min))
        end = start + datetime.timedelta(days=1)
        days.append({
            'label': '一二三四五六日'[day.weekday()],
            'count': News.objects.filter(status='approved', created_at__gte=start,
                                         created_at__lt=end).count(),
        })
    top = max([d['count'] for d in days] + [1])
    for d in days:
        d['pct'] = int(round(d['count'] * 100 / top))
    week_total = sum(d['count'] for d in days)

    recent = []
    for log in OperationLog.objects.select_related('user').order_by('-created_at')[:6]:
        recent.append({
            'who': log.user.username if log.user_id else '系统',
            'action': log.get_action_type_display(),
            'detail': (log.detail or '')[:60],
            'when': _ago(log.created_at),
        })

    context = dict(_base_context())
    context.update({
        'today_label': timezone.localtime().strftime('%m 月 %d 日').replace(' 0', ' '),
        'stats': {
            'published': cur_pub, 'published_delta': delta(cur_pub, prev_pub),
            'views': cur_views, 'views_delta': delta(cur_views, prev_views),
            'users': cur_users, 'users_delta': delta(cur_users, prev_users),
        },
        'days': days,
        'week_total': week_total,
        'recent': recent,
    })
    return render(request, 'console/overview.html', context)


# ---------------------------------------------------------------------------
# 待办 / 审核
# ---------------------------------------------------------------------------
@staff_required
def inbox(request):
    tab = request.GET.get('tab', 'news')
    if tab not in ('news', 'comments', 'reports'):
        tab = 'news'
    counts = _pending_counts()
    items = []

    if tab == 'news':
        qs = list(News.objects.filter(status='pending').select_related('author')
                  .prefetch_related('categories').order_by('created_at')[:80])
        stats = {}
        for n in qs:
            if n.author_id in stats:
                continue
            a = News.objects.filter(author_id=n.author_id)
            stats[n.author_id] = {
                'posts': a.count(),
                'ok': a.filter(status='approved').count(),
                'no': a.filter(status='rejected').count(),
            }
        for n in qs:
            items.append({
                'id': n.pk,
                'title': n.title,
                'author': n.author.username,
                'initial': _initial(n.author.username),
                'color': _color(n.author.username),
                'time': _ago(n.created_at),
                'cat': _first_cat(n),
                'content': sanitize_html(n.content),
                'cover': n.cover_image or '',
                'handle': '注册 %d 天' % max(0, (timezone.now() - n.author.date_joined).days),
                'stats': stats.get(n.author_id, {'posts': 0, 'ok': 0, 'no': 0}),
                'note': ('历史驳回：' + n.reject_reason[:40]) if n.reject_reason else '',
            })
    elif tab == 'comments':
        qs = list(Comment.objects.filter(status='pending').select_related('user', 'news')
                  .order_by('created_at')[:80])
        stats = {}
        for c in qs:
            if c.user_id in stats:
                continue
            a = Comment.objects.filter(user_id=c.user_id)
            stats[c.user_id] = {
                'comments': a.count(),
                'ok': a.filter(status='approved').count(),
                'no': a.filter(status='rejected').count(),
            }
        for c in qs:
            items.append({
                'id': c.pk,
                'user': c.user.username,
                'initial': _initial(c.user.username),
                'color': _color(c.user.username),
                'time': _ago(c.created_at),
                'on': ('《%s》' % c.news.title) if c.news_id else '留言广场',
                'content': c.content,
                'stats': stats.get(c.user_id, {'comments': 0, 'ok': 0, 'no': 0}),
            })
    else:
        for r in Report.objects.filter(status='pending').select_related('reporter').order_by('created_at')[:80]:
            target = ''
            if r.target_type == 'news':
                n = News.objects.filter(pk=r.target_id).first()
                target = n.title if n else ('资讯 #%s' % r.target_id)
            else:
                c = Comment.objects.filter(pk=r.target_id).first()
                target = (c.content[:60] if c else '评论 #%s' % r.target_id)
            items.append({
                'id': r.pk,
                'reporter': r.reporter.username,
                'initial': _initial(r.reporter.username),
                'color': _color(r.reporter.username),
                'time': _ago(r.created_at),
                'target': target,
                'reason': r.reason,
                'detail': r.reason,
                'content': target,
            })

    context = dict(_base_context())
    context.update({'tab': tab, 'counts': counts, 'items': items, 'empty': len(items) == 0})
    return render(request, 'console/inbox.html', context)


# ---------------------------------------------------------------------------
# 资讯列表 / 编辑器
# ---------------------------------------------------------------------------
def _safe_next(request):
    """Only allow same-site console paths in ?next=."""
    nxt = request.GET.get('next') or ''
    if nxt.startswith('/console/') and '//' not in nxt and '\\' not in nxt:
        return nxt
    return '/console/news/'


@staff_required
def news_list(request):
    q = (request.GET.get('q') or '').strip()
    status = request.GET.get('status') or 'all'
    category = request.GET.get('category') or ''
    tag = request.GET.get('tag') or ''
    collection = request.GET.get('collection') or ''
    flag = request.GET.get('flag') or ''
    sort = request.GET.get('sort') or 'new'
    if sort not in ('new', 'updated', 'views'):
        sort = 'new'
    order = request.GET.get('order') or 'desc'
    if order not in ('asc', 'desc'):
        order = 'desc'

    counts = dict(News.objects.values_list('status').annotate(c=Count('id')))
    flag_counts = {
        'pinned': News.objects.filter(is_pinned=True).count(),
        'hot': News.objects.filter(is_hot=True).count(),
    }

    qs = News.objects.select_related('author').prefetch_related('categories').order_by('-created_at')
    if status in STATUS_META:
        qs = qs.filter(status=status)
    if category.isdigit():
        qs = qs.filter(categories__id=int(category))
    if tag.isdigit():
        qs = qs.filter(tags__id=int(tag))
    if collection.isdigit():
        qs = qs.filter(collections__id=int(collection))
    if flag == 'pinned':
        qs = qs.filter(is_pinned=True)
    elif flag == 'hot':
        qs = qs.filter(is_hot=True)
    if q:
        cond = Q(title__icontains=q) | Q(author__username__icontains=q)
        if q.isdigit():
            cond |= Q(pk=int(q))
        qs = qs.filter(cond)

    qs = qs.distinct()
    sign = '' if order == 'asc' else '-'
    if sort == 'views':
        qs = qs.order_by(sign + 'view_count', '-created_at', '-pk')
    elif sort == 'updated':
        qs = qs.order_by(sign + 'updated_at', '-created_at', '-pk')
    else:
        qs = qs.order_by(sign + 'created_at', sign + 'pk')

    page = Paginator(qs, 20).get_page(request.GET.get('page'))

    rows = []
    for n in page.object_list:
        label, cls = STATUS_META.get(n.status, ('未知', 'gray'))
        rows.append({
            'id': n.pk, 'title': n.title, 'cat': _first_cat(n),
            'author': n.author.username, 'status': n.status, 'label': label,
            'cls': cls, 'views': n.view_count,
            'time': timezone.localtime(n.created_at).strftime('%m-%d %H:%M'),
            'is_pinned': n.is_pinned, 'is_hot': n.is_hot,
        })

    context = dict(_base_context())
    context.update({
        'rows': rows, 'page': page, 'q': q, 'status': status,
        'category': category, 'tag': tag, 'collection': collection,
        'flag': flag, 'sort': sort, 'order': order,
        'categories': list(Category.objects.all()),
        'tags': list(Tag.objects.all()),
        'collections': list(Collection.objects.all()),
        'counts': counts, 'flag_counts': flag_counts,
        'total': News.objects.count(), 'shown': page.paginator.count,
        'status_chips': [
            ('all', '全部', News.objects.count()),
            ('approved', '已通过', counts.get('approved', 0)),
            ('pending', '待审', counts.get('pending', 0)),
            ('rejected', '已驳回', counts.get('rejected', 0)),
            ('offline', '已下线', counts.get('offline', 0)),
        ],
    })
    return render(request, 'console/news_list.html', context)


@staff_required
def news_edit(request, pk=None):
    news = get_object_or_404(News, pk=pk) if pk else None
    cat_ids = list(news.categories.values_list('id', flat=True)) if news else []
    tag_ids = list(news.tags.values_list('id', flat=True)) if news else []
    col_ids = list(news.collections.values_list('id', flat=True)) if news else []

    context = dict(_base_context())
    context.update({
        'news': news,
        'next_url': _safe_next(request),
        'cats': Category.objects.all(),
        'tags': Tag.objects.all(),
        'cols': Collection.objects.all(),
        'cat_ids': cat_ids, 'tag_ids': tag_ids, 'col_ids': col_ids,
        'initial': {
            'id': news.pk if news else None,
            'title': news.title if news else '',
            'content': news.content if news else '',
            'cover_image': news.cover_image if news else '',
            'video_url': news.video_url if news else '',
            'scheduled_at': timezone.localtime(news.scheduled_at).strftime('%Y-%m-%dT%H:%M')
                            if news and news.scheduled_at else '',
            'is_pinned': bool(news.is_pinned) if news else False,
            'is_hot': bool(news.is_hot) if news else False,
            'status': news.status if news else 'approved',
            'category_ids': cat_ids, 'tag_ids': tag_ids, 'collection_ids': col_ids,
        },
    })
    return render(request, 'console/news_edit.html', context)


@require_POST
@staff_required
def api_news_save(request):
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'code': 400, 'message': '请求格式错误'}, status=400)

    pk = data.get('id')
    news = News.objects.filter(pk=pk).first() if pk else None
    if pk and not news:
        return JsonResponse({'code': 404, 'message': '资讯不存在'}, status=404)

    serializer = (NewsSubmitSerializer(news, data=data, partial=True)
                  if news else NewsSubmitSerializer(data=data))
    if not serializer.is_valid():
        message = ''
        for field, errors in serializer.errors.items():
            if isinstance(errors, list) and errors:
                message = str(errors[0])
            else:
                message = str(errors)
            break
        return JsonResponse({'code': 400, 'message': message or '请检查输入',
                             'errors': serializer.errors}, status=400)

    saved = serializer.save() if news else serializer.save(author=request.user)
    saved.is_pinned = bool(data.get('is_pinned'))
    saved.is_hot = bool(data.get('is_hot'))
    status = data.get('status')
    if status in STATUS_META:
        saved.status = status
    elif not news:
        saved.status = News.StatusChoices.APPROVED
    saved.save(update_fields=['is_pinned', 'is_hot', 'status'])
    log_operation(request.user, 'update' if news else 'create', 'news', saved.pk, saved.title)
    return JsonResponse({'code': 200, 'data': {'id': saved.pk}})


@require_POST
@staff_required
def api_news_bulk(request):
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'code': 400, 'message': '请求格式错误'}, status=400)

    ids = data.get('ids') or []
    action = data.get('action')
    qs = News.objects.filter(pk__in=ids)
    mapping = {
        'approve': ('status', 'approved'),
        'offline': ('status', 'offline'),
        'pending': ('status', 'pending'),
        'pin': ('is_pinned', True),
        'unpin': ('is_pinned', False),
        'hot': ('is_hot', True),
        'unhot': ('is_hot', False),
    }
    if action not in mapping:
        return JsonResponse({'code': 400, 'message': '未知操作'}, status=400)
    field, value = mapping[action]
    updated = qs.update(**{field: value})
    log_operation(request.user, 'update', 'news', None, '%s x%d' % (action, updated))
    return JsonResponse({'code': 200, 'data': {'updated': updated}})


@require_POST
@staff_required
def api_report_action(request, pk):
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except Exception:
        return JsonResponse({'code': 400, 'message': '请求格式错误'}, status=400)

    report = get_object_or_404(Report, pk=pk)
    action = data.get('action')
    if action == 'resolve':
        report.status = Report.StatusChoices.RESOLVED
    elif action == 'dismiss':
        report.status = Report.StatusChoices.DISMISSED
    else:
        return JsonResponse({'code': 400, 'message': '未知操作'}, status=400)

    report.handler = request.user
    report.feedback = (data.get('feedback') or '').strip()[:500]
    report.save(update_fields=['status', 'handler', 'feedback'])
    if report.reporter_id and report.reporter_id != request.user.pk:
        Notification.objects.create(
            user=report.reporter, type='report_feedback', title='你的举报已处理',
            content='你提交的举报已处理，感谢你的反馈。' + (('说明：' + report.feedback) if report.feedback else ''),
        )
    log_operation(request.user, 'update', 'report', report.pk, report.status)
    return JsonResponse({'code': 200, 'data': {'status': report.status}})


# ---------------------------------------------------------------------------
# 书籍 / 用户 / 分类 / 设置
# ---------------------------------------------------------------------------
@staff_required
def books(request):
    q = (request.GET.get('q') or '').strip()
    status = request.GET.get('status') or 'all'

    qs = Book.objects.select_related('category', 'series').order_by('-created_at')
    if status == 'published':
        qs = qs.filter(is_published=True)
    elif status == 'hidden':
        qs = qs.filter(is_published=False)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(series__name__icontains=q))

    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    rows = []
    for b in page.object_list:
        rows.append({
            'id': b.pk, 'title': b.title, 'author': b.author,
            'category': b.category.name if b.category_id else '',
            'series': b.series.name if b.series_id else '',
            'is_published': b.is_published, 'views': b.view_count,
            'downloads': b.download_count,
            'color': AVATAR_COLORS[b.pk % len(AVATAR_COLORS)],
        })

    context = dict(_base_context())
    context.update({
        'rows': rows, 'page': page, 'q': q, 'status': status,
        'total': Book.objects.count(),
        'n_pub': Book.objects.filter(is_published=True).count(),
        'n_hidden': Book.objects.filter(is_published=False).count(),
    })
    return render(request, 'console/books.html', context)


@require_POST
@staff_required
def api_book_toggle(request, pk):
    book = get_object_or_404(Book, pk=pk)
    book.is_published = not book.is_published
    book.save(update_fields=['is_published'])
    return JsonResponse({'code': 200, 'data': {'is_published': book.is_published}})


@staff_required
def users(request):
    q = (request.GET.get('q') or '').strip()
    status = request.GET.get('status') or 'all'

    qs = User.objects.annotate(
        news_count=Count('news_set', distinct=True),
        comment_count=Count('comments', distinct=True),
    ).order_by('-date_joined')
    if status in ('active', 'muted', 'banned', 'deleted'):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))

    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    rows = []
    for u in page.object_list:
        rows.append({
            'id': u.pk, 'username': u.username,
            'initial': _initial(u.username), 'color': _color(u.username),
            'email': u.email or '',
            'news_count': u.news_count, 'comment_count': u.comment_count,
            'status_label': u.get_status_display(),
            'status_cls': {'active': 'ok', 'muted': 'warn', 'banned': 'bad',
                           'deleted': 'gray'}.get(u.status, 'gray'),
            'is_staff': u.is_staff,
            'date_joined': timezone.localtime(u.date_joined).strftime('%Y-%m-%d'),
            'last_login': timezone.localtime(u.last_login).strftime('%Y-%m-%d')
                          if u.last_login else '—',
        })

    context = dict(_base_context())
    context.update({'rows': rows, 'page': page, 'q': q, 'status': status,
                    'total': User.objects.count()})
    return render(request, 'console/users.html', context)


@staff_required
def taxonomy(request):
    categories = [{'obj': c, 'n': c.news_set.count()} for c in Category.objects.all()]
    tags = [{'obj': t, 'n': t.news_set.count()} for t in Tag.objects.all()]
    collections = [{'obj': c, 'n': c.news_set.count()} for c in Collection.objects.all()]

    context = dict(_base_context())
    context.update({'categories': categories, 'tags': tags, 'collections': collections})
    return render(request, 'console/taxonomy.html', context)


@staff_required
def media(request):
    context = dict(_base_context())
    return render(request, 'console/media.html', context)


@staff_required
def settings_home(request):
    context = dict(_base_context())
    return render(request, 'console/settings.html', context)
