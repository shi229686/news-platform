from django.db import models
from django.conf import settings
from django.utils import timezone

from .constants import ERA_CHOICES


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='标签名称')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'news_tags'
        verbose_name = '标签'
        verbose_name_plural = '标签'
        ordering = ['name']

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=50, verbose_name='分类名称')
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='上级分类'
    )
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'news_categories'
        verbose_name = '分类'
        verbose_name_plural = '分类'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name


class Collection(models.Model):
    name = models.CharField(max_length=100, verbose_name='合集名称')
    description = models.TextField(blank=True, verbose_name='合集描述')
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='上级合集'
    )
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'news_collections'
        verbose_name = '合集'
        verbose_name_plural = '合集'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name


class News(models.Model):
    class StatusChoices(models.TextChoices):
        PENDING = 'pending', '待审核'
        APPROVED = 'approved', '已通过'
        REJECTED = 'rejected', '已驳回'
        OFFLINE = 'offline', '已下线'

    title = models.CharField(max_length=200, verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    cover_image = models.URLField(max_length=500, blank=True, verbose_name='封面图')
    cover_images = models.JSONField(default=list, blank=True, verbose_name='封面图集')
    video_url = models.URLField(max_length=500, blank=True, verbose_name='视频地址')
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='news_set',
        verbose_name='作者'
    )
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.PENDING,
        db_index=True,
        verbose_name='状态'
    )
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    is_hot = models.BooleanField(default=False, verbose_name='是否热门')
    view_count = models.IntegerField(default=0, verbose_name='浏览量')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    reject_reason = models.TextField(blank=True, verbose_name='驳回原因')
    scheduled_at = models.DateTimeField(null=True, blank=True, verbose_name='定时发布时间')
    event_period = models.CharField(
        max_length=16, blank=True, db_index=True, choices=ERA_CHOICES,
        verbose_name='事件年代')
    event_year = models.PositiveSmallIntegerField(
        null=True, blank=True, verbose_name='事件年份')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    tags = models.ManyToManyField(
        Tag, through='NewsTag', through_fields=('news', 'tag'),
        verbose_name='标签'
    )
    categories = models.ManyToManyField(
        Category, through='NewsCategory',
        verbose_name='分类'
    )
    collections = models.ManyToManyField(
        Collection, through='NewsCollection',
        verbose_name='合集'
    )

    class Meta:
        db_table = 'news'
        verbose_name = '资讯'
        verbose_name_plural = '资讯'
        ordering = ['-is_pinned', '-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['author', 'status']),
            models.Index(fields=['is_hot', 'created_at']),
            models.Index(fields=['scheduled_at']),
        ]

    def __str__(self):
        return self.title


class NewsTag(models.Model):
    news = models.ForeignKey(News, on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'news_tag_relations'
        verbose_name = '资讯标签关联'
        verbose_name_plural = '资讯标签关联'
        constraints = [
            models.UniqueConstraint(fields=['news', 'tag'], name='uq_news_tag')
        ]

    def __str__(self):
        return f'{self.news_id} - {self.tag_id}'


class NewsCategory(models.Model):
    news = models.ForeignKey(News, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'news_category_relations'
        verbose_name = '资讯分类关联'
        verbose_name_plural = '资讯分类关联'
        constraints = [
            models.UniqueConstraint(fields=['news', 'category'], name='uq_news_category')
        ]

    def __str__(self):
        return f'{self.news_id} - {self.category_id}'


class NewsCollection(models.Model):
    news = models.ForeignKey(News, on_delete=models.CASCADE)
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'news_collection_relations'
        verbose_name = '资讯合集关联'
        verbose_name_plural = '资讯合集关联'
        constraints = [
            models.UniqueConstraint(fields=['news', 'collection'], name='uq_news_collection')
        ]

    def __str__(self):
        return f'{self.news_id} - {self.collection_id}'


class Like(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='news_like_set',
    )
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='like_set',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        db_table = 'news_likes'
        verbose_name = '点赞'
        verbose_name_plural = '点赞'
        constraints = [
            models.UniqueConstraint(fields=['user', 'news'], name='uq_news_user_like')
        ]

    def __str__(self):
        return f'{self.user_id} liked {self.news_id}'


class GuestLike(models.Model):
    """游客点赞：用 cookie 里的 guest_id 去重。"""

    guest_id = models.CharField(max_length=32, db_index=True, verbose_name='游客标识')
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='guest_like_set',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        db_table = 'news_guest_likes'
        verbose_name = '游客点赞'
        verbose_name_plural = '游客点赞'
        constraints = [
            models.UniqueConstraint(fields=['guest_id', 'news'], name='uq_news_guest_like')
        ]

    def __str__(self):
        return f'{self.guest_id} liked {self.news_id}'


class ViewLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='news_view_logs',
    )
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='view_logs',
    )
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    viewed_date = models.DateField(verbose_name='浏览日期')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='浏览时间')

    class Meta:
        db_table = 'news_view_logs'
        verbose_name = '浏览日志'
        verbose_name_plural = '浏览日志'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'news', 'viewed_date'],
                name='uq_view_log_user_date'
            ),
            models.UniqueConstraint(
                fields=['ip_address', 'news', 'viewed_date'],
                name='uq_view_log_ip_date'
            ),
        ]
        indexes = [
            models.Index(fields=['news', 'viewed_date']),
            models.Index(fields=['ip_address', 'viewed_date']),
        ]

    def __str__(self):
        return f'{self.news_id} viewed on {self.viewed_date}'


class BrowsingHistory(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='browsing_history',
        verbose_name='用户'
    )
    news = models.ForeignKey(
        News, on_delete=models.CASCADE, related_name='browsing_history',
        verbose_name='资讯'
    )
    viewed_at = models.DateTimeField(auto_now_add=True, verbose_name='浏览时间')

    class Meta:
        db_table = 'news_browsing_history'
        verbose_name = '浏览历史'
        verbose_name_plural = '浏览历史'
        ordering = ['-viewed_at']
        indexes = [
            models.Index(fields=['user', '-viewed_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'news'],
                name='uq_browsing_history_user_news'
            )
        ]

    def __str__(self):
        return f'{self.user_id} viewed {self.news_id}'


class Banner(models.Model):
    title = models.CharField(max_length=200, blank=True, default='', verbose_name='标题')
    image = models.URLField(max_length=500, verbose_name='图片URL')
    link_url = models.CharField(max_length=500, blank=True, verbose_name='链接地址')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'news_banners'
        verbose_name = '首页轮播图'
        verbose_name_plural = '首页轮播图'
        ordering = ['sort_order', '-created_at']

    def __str__(self):
        return self.title or f'轮播图#{self.id}'