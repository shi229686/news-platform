"""资料书架：公开浏览、登录下载、管理员维护外链。"""
import logging
import os
import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import permissions
from rest_framework.views import APIView

from config.api import fail, ok

from .models import Book, BookSeries, BookCategory

logger = logging.getLogger('rmws')

PAGE_SIZE = 12

DOWNLOAD_GAP = 10
DOWNLOAD_PER_MINUTE = 5
DOWNLOAD_PER_DAY = 50
DOWNLOAD_BLOCK_SECONDS = 86400


def _download_limit(request):
    """下载限速：放行返回 None，否则返回 (提示语, Retry-After 秒)。"""
    uid = request.user.pk
    try:
        block_key = 'dl:block:%s' % uid
        if cache.get(block_key):
            return ('该账号下载过于频繁，已被临时限制 24 小时。', DOWNLOAD_BLOCK_SECONDS)

        gap_key = 'dl:gap:%s' % uid
        if cache.get(gap_key):
            return ('两次下载需间隔 10 秒，请稍后再试。', DOWNLOAD_GAP)

        minute_key = 'dl:min:%s:%s' % (uid, int(time.time() // 60))
        cache.add(minute_key, 0, 70)
        per_minute = cache.incr(minute_key)

        day_key = 'dl:day:%s:%s' % (uid, time.strftime('%Y%m%d'))
        cache.add(day_key, 0, 86400)
        per_day = cache.incr(day_key)

        if per_minute > DOWNLOAD_PER_MINUTE or per_day > DOWNLOAD_PER_DAY:
            cache.set(block_key, 1, DOWNLOAD_BLOCK_SECONDS)
            logger.warning('download limit hit user=%s minute=%s day=%s', uid, per_minute, per_day)
            return ('下载次数超出限制，该账号已被临时限制 24 小时。', DOWNLOAD_BLOCK_SECONDS)

        cache.set(gap_key, 1, DOWNLOAD_GAP)
        return None
    except Exception:
        logger.exception('download limiter failed, fail-open')
        return None


def _limited_response(request, message, retry_after):
    html = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>下载受限 - 资料书架</title>'
        '<style>body{font-family:system-ui,"Microsoft YaHei",sans-serif;background:#f5f6fa;'
        'display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}'
        '.box{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:32px 36px;'
        'max-width:420px;text-align:center;box-shadow:0 8px 24px rgba(0,0,0,.08)}'
        'h1{font-size:1.1rem;color:#1a202c;margin:0 0 10px}p{color:#4a5568;font-size:.9rem;line-height:1.7}'
        'a{display:inline-block;margin-top:14px;color:#1a365d;font-size:.85rem}</style></head>'
        '<body><div class="box"><h1>下载受限</h1><p>%s</p>'
        '<a href="/books/">返回资料书架</a></div></body></html>' % message
    )
    response = HttpResponse(html, status=429, content_type='text/html; charset=utf-8')
    response['Retry-After'] = str(retry_after)
    return response


def _categories():
    return [{'id': c.id, 'name': c.name} for c in BookCategory.objects.all()]


def _book_payload(book, detail=False, request=None):
    data = {
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'category': book.category.name if book.category_id else '',
        'category_id': book.category_id,
        'series': book.series.name if book.series_id else '',
        'series_id': book.series_id,
        'volume_label': book.volume_label,
        'volume_order': book.volume_order,
        'cover_image': book.cover_image,
        'summary': book.summary,
        'source_name': book.source_name,
        'is_published': book.is_published,
        'is_featured': book.is_featured,
        'sort_order': book.sort_order,
        'view_count': book.view_count,
        'download_count': book.download_count,
        'has_download': bool(book.download_url),
        'created_at': book.created_at.strftime('%Y-%m-%d'),
    }
    if detail:
        data['updated_at'] = book.updated_at.strftime('%Y-%m-%d %H:%M')
        if request is not None and request.user.is_authenticated:
            data['download_url'] = book.download_url
            data['extract_code'] = book.extract_code
    return data


# ---------------------------------------------------------------------------
# 书架条目：同一丛书的各卷合并成一张卡
# ---------------------------------------------------------------------------
def _shelf_entries(queryset):
    books = list(queryset.select_related('series', 'category'))
    series_ids = {b.series_id for b in books if b.series_id}
    counts = {}
    if series_ids:
        counts = dict(
            Book.objects.filter(series_id__in=series_ids, is_published=True)
            .values_list('series_id')
            .annotate(total=Count('id'))
        )

    entries = []
    seen_series = set()
    for book in books:
        if book.series_id:
            if book.series_id in seen_series:
                continue
            seen_series.add(book.series_id)
            entries.append({
                'kind': 'series',
                'series': book.series,
                'first': book,
                'cover': book.cover_image,
                'count': counts.get(book.series_id, 1),
            })
        else:
            entries.append({'kind': 'book', 'book': book})
    return entries


# ---------------------------------------------------------------------------
# 页面
# ---------------------------------------------------------------------------
def books_view(request):
    qs = Book.objects.filter(is_published=True).order_by('-is_featured', 'sort_order', '-created_at')
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(series__name__icontains=q))
    category = (request.GET.get('category') or '').strip()
    if category.isdigit():
        qs = qs.filter(category_id=int(category))

    view = (request.GET.get('view') or '').strip()
    featured_view = not q and not category.isdigit() and view != 'all'
    if featured_view:
        qs = qs.filter(is_featured=True)

    entries = _shelf_entries(qs)
    paginator = Paginator(entries, PAGE_SIZE)
    page = paginator.get_page(request.GET.get('page'))

    all_total = len(_shelf_entries(Book.objects.filter(is_published=True)))

    return render(request, 'pages/books.html', {
        'page': page,
        'total': paginator.count,
        'all_total': all_total,
        'all_count': Book.objects.filter(is_published=True).count(),
        'categories': BookCategory.objects.all(),
        'active_category': category,
        'q': q,
        'featured_view': featured_view,
        'view_all': view == 'all',
    })


def book_series_view(request, pk):
    series = get_object_or_404(BookSeries, pk=pk)
    volumes = series.books.filter(is_published=True).order_by('volume_order', 'sort_order', 'id')
    if not volumes.exists():
        raise Http404('这套丛书还没有上架的书')
    return render(request, 'pages/book_series.html', {
        'series': series,
        'volumes': volumes,
        'cover': volumes[0].cover_image if volumes else '',
    })


def book_series_download_view(request, pk):
    series = get_object_or_404(BookSeries, pk=pk)
    if not request.user.is_authenticated:
        return redirect('/login/?next=/books/series/%d/download/' % pk)

    limited = _download_limit(request)
    if limited:
        return _limited_response(request, limited[0], limited[1])

    if not series.download_url:
        return redirect('/books/series/%d/' % pk)
    return redirect(series.download_url)


def book_detail_view(request, pk):
    book = get_object_or_404(Book.objects.select_related('category', 'series'), pk=pk, is_published=True)

    seen = request.session.get('book_seen') or []
    if pk not in seen:
        Book.objects.filter(pk=pk).update(view_count=F('view_count') + 1)
        seen.append(pk)
        request.session['book_seen'] = seen[-100:]
        book.refresh_from_db(fields=['view_count'])

    siblings = []
    if book.series_id:
        siblings = list(
            book.series.books.filter(is_published=True)
            .order_by('volume_order', 'sort_order', 'id')
            .values('id', 'title', 'volume_label')
        )

    download_url = book.download_url or (book.series.download_url if book.series_id else '')
    extract_code = book.extract_code or (book.series.extract_code if book.series_id else '')
    source_name = book.source_name or (book.series.source_name if book.series_id else '')

    context = {
        'book': book,
        'siblings': siblings,
        'download_url': download_url,
        'extract_code': extract_code,
        'source_name': source_name,
        'local_file': bool(book.local_file),
    }
    if book.series_id:
        index = next((i for i, s in enumerate(siblings) if s['id'] == book.id), -1)
        context['prev_volume'] = siblings[index - 1] if index > 0 else None
        context['next_volume'] = siblings[index + 1] if 0 <= index < len(siblings) - 1 else None
    return render(request, 'pages/book_detail.html', context)


@ensure_csrf_cookie
def books_manage_view(request):
    if not request.user.is_staff:
        return redirect('/login/?next=/books/manage/')
    return render(request, 'pages/books_manage.html')


def book_download_view(request, pk):
    book = get_object_or_404(Book, pk=pk, is_published=True)
    if not request.user.is_authenticated:
        return redirect('/login/?next=/books/%d/download/' % pk)

    limited = _download_limit(request)
    if limited:
        return _limited_response(request, limited[0], limited[1])

    if book.local_file:
        path = os.path.join(settings.BASE_DIR, book.local_file)
        if os.path.isfile(path):
            Book.objects.filter(pk=pk).update(download_count=F('download_count') + 1)
            return FileResponse(
                open(path, 'rb'),
                as_attachment=True,
                filename=os.path.basename(book.local_file),
            )

    url = book.download_url or (book.series.download_url if book.series_id else '')
    if not url:
        return redirect('/books/%d/' % pk)
    Book.objects.filter(pk=pk).update(download_count=F('download_count') + 1)
    return redirect(url)


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------
class BookListAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Book.objects.filter(is_published=True).select_related('category', 'series')
        q = (request.GET.get('q') or '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(series__name__icontains=q))
        category = (request.GET.get('category') or '').strip()
        if category.isdigit():
            qs = qs.filter(category_id=int(category))
        return ok({
            'books': [_book_payload(b, request=request) for b in qs],
            'categories': _categories(),
        })


class BookManageAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = Book.objects.select_related('category', 'series')
        return ok({
            'books': [_book_payload(b, detail=True, request=request) for b in qs],
            'categories': _categories(),
            'series': [{'id': s.id, 'name': s.name} for s in BookSeries.objects.all()],
        })

    def post(self, request, pk=None):
        if pk is not None:
            book = get_object_or_404(Book, pk=pk)
        else:
            book = Book(created_by=request.user if request.user.is_authenticated else None)

        error = _apply(book, request.data)
        if error:
            return fail(error)
        book.save()
        return ok({'book': _book_payload(book, detail=True, request=request)}, message='已保存')


class BookManageDeleteAPIView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        book = get_object_or_404(Book, pk=pk)
        book.delete()
        return ok(message='已删除')


def _apply(book, data):
    title = (data.get('title') or '').strip()
    if not title:
        return '书名不能为空'
    url = (data.get('download_url') or '').strip()
    if url and not (url.startswith('http://') or url.startswith('https://')):
        return '下载链接必须以 http:// 或 https:// 开头'

    book.title = title[:200]
    book.author = (data.get('author') or '').strip()[:100]
    book.cover_image = (data.get('cover_image') or '').strip()[:500]
    book.summary = (data.get('summary') or '').strip()
    book.download_url = url[:1000]
    book.source_name = (data.get('source_name') or '').strip()[:50]
    book.extract_code = (data.get('extract_code') or '').strip()[:20]
    book.is_published = bool(data.get('is_published', True))
    book.is_featured = bool(data.get('is_featured', False))
    try:
        book.sort_order = int(data.get('sort_order') or 0)
    except (TypeError, ValueError):
        book.sort_order = 0
    try:
        book.volume_order = int(data.get('volume_order') or 0)
    except (TypeError, ValueError):
        book.volume_order = 0
    book.volume_label = (data.get('volume_label') or '').strip()[:50]

    category_name = (data.get('category') or '').strip()
    if category_name:
        category, _ = BookCategory.objects.get_or_create(name=category_name[:50])
        book.category = category
    else:
        book.category = None

    series_name = (data.get('series') or '').strip()
    if series_name:
        series, _ = BookSeries.objects.get_or_create(name=series_name[:120])
        book.series = series
    else:
        book.series = None
    return ''
