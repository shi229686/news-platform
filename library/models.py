from django.conf import settings
from django.db import models


class BookCategory(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='分类名称')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'library_categories'
        verbose_name = '书籍分类'
        verbose_name_plural = '书籍分类'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name


class BookSeries(models.Model):
    name = models.CharField(max_length=120, unique=True, verbose_name='丛书名称')
    summary = models.TextField(blank=True, verbose_name='丛书简介')
    download_url = models.URLField(max_length=1000, blank=True, verbose_name='整包下载链接')
    extract_code = models.CharField(max_length=20, blank=True, verbose_name='提取码')
    source_name = models.CharField(max_length=50, blank=True, default='百度网盘', verbose_name='来源')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'library_series'
        verbose_name = '丛书'
        verbose_name_plural = '丛书'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=200, verbose_name='书名')
    author = models.CharField(max_length=100, blank=True, verbose_name='作者/编者')
    category = models.ForeignKey(
        BookCategory, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='books', verbose_name='分类'
    )
    series = models.ForeignKey(
        BookSeries, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='books', verbose_name='所属丛书'
    )
    volume_label = models.CharField(max_length=50, blank=True, verbose_name='卷/册名')
    volume_order = models.IntegerField(default=0, verbose_name='卷序')
    cover_image = models.URLField(max_length=500, blank=True, verbose_name='封面图')
    summary = models.TextField(blank=True, verbose_name='简介')
    download_url = models.URLField(max_length=1000, blank=True, verbose_name='下载链接')
    local_file = models.CharField(max_length=300, blank=True, verbose_name='站内文件')
    source_name = models.CharField(max_length=50, blank=True, verbose_name='来源')
    extract_code = models.CharField(max_length=20, blank=True, verbose_name='提取码')
    is_published = models.BooleanField(default=True, db_index=True, verbose_name='上架')
    is_featured = models.BooleanField(default=False, db_index=True, verbose_name='推荐/置顶')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    view_count = models.IntegerField(default=0, verbose_name='浏览量')
    download_count = models.IntegerField(default=0, verbose_name='下载量')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='books_created', verbose_name='录入人'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'library_books'
        verbose_name = '书籍'
        verbose_name_plural = '书籍'
        ordering = ['-is_featured', 'sort_order', '-created_at']
        indexes = [
            models.Index(fields=['is_published', 'is_featured', 'sort_order']),
        ]

    def __str__(self):
        return self.title

    @property
    def is_downloadable(self):
        return bool(self.download_url or self.local_file)
