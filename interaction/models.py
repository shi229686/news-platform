from django.db import models
from django.conf import settings


class Comment(models.Model):
    class StatusChoices(models.TextChoices):
        PENDING = 'pending', '待审核'
        APPROVED = 'approved', '已通过'
        REJECTED = 'rejected', '已驳回'

    content = models.TextField(verbose_name='评论内容')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='评论用户',
    )
    news = models.ForeignKey(
        'news.News',
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='comments',
        verbose_name='关联资讯',
    )
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='replies',
        verbose_name='父评论',
    )
    status = models.CharField(
        max_length=20, choices=StatusChoices.choices,
        default=StatusChoices.PENDING, verbose_name='审核状态',
    )
    reject_reason = models.TextField(blank=True, default='', verbose_name='驳回原因')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '评论'
        verbose_name_plural = '评论'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user_id} {self.content[:20]}'


class CommentLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comment_likes',
    )
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = '评论点赞'
        verbose_name_plural = '评论点赞'
        constraints = [
            models.UniqueConstraint(fields=['user', 'comment'], name='uq_comment_like')
        ]


class GuestCommentLike(models.Model):
    """游客评论点赞：用 cookie 里的 guest_id 去重。"""

    guest_id = models.CharField(max_length=32, db_index=True, verbose_name='游客标识')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name='guest_likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'comment_guest_likes'
        verbose_name = '游客评论点赞'
        verbose_name_plural = '游客评论点赞'
        constraints = [
            models.UniqueConstraint(fields=['guest_id', 'comment'], name='uq_comment_guest_like')
        ]


class Report(models.Model):
    class StatusChoices(models.TextChoices):
        PENDING = 'pending', '待处理'
        RESOLVED = 'resolved', '已处理'
        DISMISSED = 'dismissed', '已驳回'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='reports', verbose_name='举报用户',
    )
    target_type = models.CharField(max_length=20, verbose_name='举报目标类型')
    target_id = models.IntegerField(verbose_name='举报目标ID')
    reason = models.TextField(verbose_name='举报原因')
    status = models.CharField(
        max_length=20, choices=StatusChoices.choices,
        default=StatusChoices.PENDING, verbose_name='处理状态',
    )
    handler = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='handled_reports', verbose_name='处理人',
    )
    feedback = models.TextField(verbose_name='处理反馈', blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='举报时间')

    class Meta:
        verbose_name = '举报'
        verbose_name_plural = '举报'
        ordering = ['-created_at']


class Notification(models.Model):
    TYPE_CHOICES = [
        ('review_result', '审核结果'),
        ('news_review_result', '投稿审核结果'),
        ('comment_review_result', '评论审核结果'),
        ('reply', '评论回复'),
        ('account_action', '账号处罚'),
        ('permission_change', '权限变更'),
        ('system', '系统公告'),
        ('report_feedback', '举报反馈'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='notifications', verbose_name='接收用户',
    )
    type = models.CharField(max_length=50, choices=TYPE_CHOICES, verbose_name='通知类型')
    title = models.CharField(max_length=200, verbose_name='通知标题')
    content = models.TextField(verbose_name='通知内容', blank=True, default='')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '通知'
        verbose_name_plural = '通知'
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.type}] {self.title}'