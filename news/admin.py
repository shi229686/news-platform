from django import forms
from django.contrib import admin
from django.utils.html import format_html

from content_control.sanitizer import sanitize_html
from content_control.services import log_operation

from .models import (Banner, BrowsingHistory, Category, Collection, Like, News,
                     NewsCategory, NewsCollection, NewsTag, Tag, ViewLog)
from .widgets import RichEditorWidget


class NewsTagInline(admin.TabularInline):
    model = NewsTag
    extra = 1


class NewsCategoryInline(admin.TabularInline):
    model = NewsCategory
    extra = 1


class NewsCollectionInline(admin.TabularInline):
    model = NewsCollection
    extra = 1


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'created_at']
    search_fields = ['name']
    ordering = ['name']
    list_per_page = 50


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'parent', 'sort_order', 'created_at']
    list_filter = ['parent']
    search_fields = ['name']
    ordering = ['sort_order', 'id']
    list_per_page = 50


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'parent', 'sort_order', 'created_at']
    list_filter = ['parent']
    search_fields = ['name', 'description']
    ordering = ['sort_order', 'id']
    list_per_page = 50


class NewsForm(forms.ModelForm):
    class Meta:
        model = News
        fields = '__all__'
        widgets = {
            'content': RichEditorWidget(attrs={'rows': 20}),
        }

    def clean_content(self):
        # Admin authored HTML is sanitised with the same policy as user input.
        return sanitize_html(self.cleaned_data.get('content', ''))


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    form = NewsForm
    list_display = [
        'id', 'cover_preview', 'title', 'author', 'status',
        'is_pinned', 'is_hot', 'view_count', 'like_count', 'created_at',
    ]
    list_filter = ['status', 'is_pinned', 'is_hot', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    readonly_fields = ['view_count', 'like_count', 'created_at', 'updated_at']
    list_editable = ['status', 'is_pinned', 'is_hot']
    inlines = [NewsTagInline, NewsCategoryInline, NewsCollectionInline]
    list_per_page = 50
    list_select_related = ['author']

    fieldsets = [
        ('基本信息', {'fields': ['title', 'content', 'author', 'status']}),
        ('媒体', {'fields': ['cover_image', 'cover_images', 'video_url']}),
        ('属性', {'fields': ['is_pinned', 'is_hot', 'scheduled_at',
                            'event_period', 'event_year']}),
        ('统计', {'fields': ['view_count', 'like_count']}),
        ('审核', {'fields': ['reject_reason']}),
        ('时间', {'fields': ['created_at', 'updated_at']}),
    ]
    actions = ['approve_news', 'reject_news', 'offline_news',
               'pin_news', 'unpin_news', 'mark_hot', 'unmark_hot']

    def cover_preview(self, obj):
        if obj.cover_image:
            return format_html(
                '<img src="{}" style="max-width:80px;max-height:60px;'
                'border-radius:4px;object-fit:cover;">', obj.cover_image)
        return '-'
    cover_preview.short_description = '封面'

    def save_model(self, request, obj, form, change):
        obj.content = sanitize_html(obj.content)
        super().save_model(request, obj, form, change)
        log_operation(request.user, 'update' if change else 'create',
                      'news', obj.pk, obj.title)

    def _bulk(self, request, queryset, action, field, value, label):
        count = queryset.update(**{field: value})
        for news_id in queryset.values_list('pk', flat=True):
            log_operation(request.user, action, 'news', news_id, label)
        self.message_user(request, '%s %s 篇资讯' % (label, count))

    def approve_news(self, request, queryset):
        self._bulk(request, queryset, 'approve', 'status',
                   News.StatusChoices.APPROVED, '已通过')
    approve_news.short_description = '批量通过'

    def reject_news(self, request, queryset):
        self._bulk(request, queryset, 'reject', 'status',
                   News.StatusChoices.REJECTED, '已驳回')
    reject_news.short_description = '批量驳回'

    def offline_news(self, request, queryset):
        self._bulk(request, queryset, 'update', 'status',
                   News.StatusChoices.OFFLINE, '已下线')
    offline_news.short_description = '批量下线'

    def pin_news(self, request, queryset):
        self._bulk(request, queryset, 'update', 'is_pinned', True, '已置顶')
    pin_news.short_description = '批量置顶'

    def unpin_news(self, request, queryset):
        self._bulk(request, queryset, 'update', 'is_pinned', False, '已取消置顶')
    unpin_news.short_description = '取消置顶'

    def mark_hot(self, request, queryset):
        self._bulk(request, queryset, 'update', 'is_hot', True, '已加精')
    mark_hot.short_description = '批量加精'

    def unmark_hot(self, request, queryset):
        self._bulk(request, queryset, 'update', 'is_hot', False, '已取消加精')
    unmark_hot.short_description = '取消加精'


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'news', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username']
    list_per_page = 50


@admin.register(ViewLog)
class ViewLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'news', 'user', 'ip_address', 'viewed_date', 'created_at']
    list_filter = ['viewed_date']
    readonly_fields = ['news', 'user', 'ip_address', 'viewed_date', 'created_at']
    list_per_page = 50


@admin.register(BrowsingHistory)
class BrowsingHistoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'news', 'viewed_at']
    list_filter = ['viewed_at']
    readonly_fields = ['user', 'news', 'viewed_at']
    list_per_page = 50


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'image', 'link_url', 'sort_order', 'is_active', 'created_at']
    list_editable = ['sort_order', 'is_active']
    list_filter = ['is_active']
    search_fields = ['title']
    ordering = ['sort_order', '-created_at']
    list_per_page = 50
