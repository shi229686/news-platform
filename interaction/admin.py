from django.contrib import admin

from content_control.services import log_operation

from .models import Comment, CommentLike, Notification, Report


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'news_title', 'user', 'content_preview', 'status',
                    'like_count', 'created_at')
    list_filter = ('status', 'news', 'created_at')
    search_fields = ('content', 'user__username')
    list_per_page = 50
    list_select_related = ('user', 'news')
    actions = ['approve_comments', 'reject_comments']

    def news_title(self, obj):
        if obj.news:
            return obj.news.title[:40]
        return '留言广场'
    news_title.short_description = '所属资讯'
    news_title.admin_order_field = 'news__title'

    def content_preview(self, obj):
        return obj.content[:40] + '...' if len(obj.content) > 40 else obj.content
    content_preview.short_description = '评论内容'

    def _bulk(self, request, queryset, action, status_value, label):
        count = queryset.update(status=status_value)
        for comment_id in queryset.values_list('pk', flat=True):
            log_operation(request.user, action, 'comment', comment_id, label)
        self.message_user(request, '%s %s 条评论' % (label, count))

    def approve_comments(self, request, queryset):
        self._bulk(request, queryset, 'approve', 'approved', '已通过')
    approve_comments.short_description = '批量通过'

    def reject_comments(self, request, queryset):
        self._bulk(request, queryset, 'reject', 'rejected', '已驳回')
    reject_comments.short_description = '批量驳回'


@admin.register(CommentLike)
class CommentLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'comment', 'created_at')
    list_filter = ('created_at',)
    list_per_page = 50


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reporter', 'target_type', 'target_id', 'status', 'created_at')
    list_filter = ('status', 'target_type', 'created_at')
    list_per_page = 50
    actions = ['mark_resolved', 'mark_dismissed']

    def mark_resolved(self, request, queryset):
        count = queryset.update(status='resolved', handler=request.user)
        for report_id in queryset.values_list('pk', flat=True):
            log_operation(request.user, 'update', 'report', report_id, '已处理')
        self.message_user(request, '已处理 %s 条举报' % count)
    mark_resolved.short_description = '标记为已处理'

    def mark_dismissed(self, request, queryset):
        count = queryset.update(status='dismissed', handler=request.user)
        for report_id in queryset.values_list('pk', flat=True):
            log_operation(request.user, 'update', 'report', report_id, '已驳回')
        self.message_user(request, '已驳回 %s 条举报' % count)
    mark_dismissed.short_description = '标记为已驳回'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'type', 'title', 'is_read', 'created_at')
    list_filter = ('type', 'is_read', 'created_at')
    search_fields = ('title', 'content')
    list_per_page = 50
