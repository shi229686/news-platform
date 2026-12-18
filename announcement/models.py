from django.db import models
from django.core.cache import cache

CACHE_KEY = 'rmws:announcement:v2'


def _invalidate():
    try:
        cache.delete(CACHE_KEY)
    except Exception:
        pass


class Announcement(models.Model):
    title = models.CharField(max_length=200, verbose_name='公告标题')
    content = models.TextField(verbose_name='公告内容')
    is_active = models.BooleanField(default=True, verbose_name='是否有效')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        ordering = ['-created_at']
        verbose_name = '公告'
        verbose_name_plural = '公告'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from content_control.sanitizer import sanitize_html
        self.content = sanitize_html(self.content)
        super().save(*args, **kwargs)
        _invalidate()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        _invalidate()
