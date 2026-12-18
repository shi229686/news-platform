from django.db import models
from django.conf import settings

class SensitiveWord(models.Model):
    word = models.CharField(max_length=100, unique=True, verbose_name='敏感词')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        ordering = ['-created_at']
        verbose_name = '敏感词'
        verbose_name_plural = '敏感词'

    def __str__(self):
        return self.word

class OperationLog(models.Model):
    ACTION_CHOICES = (
        ('create', '创建'),
        ('update', '更新'),
        ('delete', '删除'),
        ('approve', '审核通过'),
        ('reject', '审核驳回'),
        ('ban', '封禁'),
        ('unban', '解封'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='操作用户')
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES, verbose_name='操作类型')
    target_type = models.CharField(max_length=50, verbose_name='操作对象类型')
    target_id = models.IntegerField(null=True, blank=True, verbose_name='操作对象ID')
    detail = models.TextField(blank=True, verbose_name='操作详情')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')

    class Meta:
        ordering = ['-created_at']
        verbose_name = '操作日志'
        verbose_name_plural = '操作日志'

    def __str__(self):
        return f'{self.get_action_type_display()} - {self.target_type}({self.target_id})'