from django.db import models


class FriendlyLink(models.Model):
    name = models.CharField(max_length=100, verbose_name='链接名称')
    url = models.URLField(max_length=500, verbose_name='链接地址')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    is_active = models.BooleanField(default=True, verbose_name='是否显示')

    class Meta:
        ordering = ['sort_order', 'id']
        verbose_name = '友情链接'
        verbose_name_plural = '友情链接'

    def __str__(self):
        return self.name
