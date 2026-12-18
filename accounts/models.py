import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models, transaction
from django.utils import timezone


class User(AbstractUser):
    # Email is the password-recovery identifier, so it must be unique.
    # Empty values are normalised to NULL to allow multiple users without email.
    email = models.EmailField('email address', blank=True, null=True, unique=True)

    avatar = models.URLField(max_length=500, blank=True, default='')
    status = models.CharField(max_length=20, choices=[
        ('active', '正常'),
        ('muted', '禁言中'),
        ('banned', '已封号'),
        ('deleted', '已注销'),
    ], default='active')
    can_submit = models.BooleanField(default=True, verbose_name='投稿权限')
    can_comment = models.BooleanField(default=True, verbose_name='评论权限')
    phone = models.CharField(max_length=20, blank=True, default='')

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'

    def save(self, *args, **kwargs):
        if self.email == '':
            self.email = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username


class EmailVerificationCode(models.Model):
    MAX_ATTEMPTS = 5

    email = models.EmailField(verbose_name='邮箱')
    code = models.CharField(max_length=6, verbose_name='验证码')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expires_at = models.DateTimeField(verbose_name='过期时间')
    is_used = models.BooleanField(default=False, verbose_name='已使用')
    attempts = models.PositiveSmallIntegerField(default=0, verbose_name='尝试次数')

    class Meta:
        verbose_name = '邮箱验证码'
        verbose_name_plural = '邮箱验证码'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.email} - {self.code}'

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at

    @classmethod
    def generate_code(cls):
        # secrets, not random: the code must not be predictable.
        return str(secrets.randbelow(10 ** 6)).zfill(6)

    @classmethod
    def create_for_email(cls, email, valid_minutes=5):
        email = (email or '').strip()
        cls.objects.filter(email__iexact=email, is_used=False).update(is_used=True)
        return cls.objects.create(
            email=email,
            code=cls.generate_code(),
            expires_at=timezone.now() + timezone.timedelta(minutes=valid_minutes),
        )

    @classmethod
    def consume(cls, email, code, max_attempts=None):
        """Atomically validate and burn a code.

        Returns (ok, message). Wrong guesses are counted so a six digit code
        cannot be brute-forced.
        """
        email = (email or '').strip()
        code = (code or '').strip()
        max_attempts = max_attempts or cls.MAX_ATTEMPTS

        with transaction.atomic():
            record = (
                cls.objects.select_for_update()
                .filter(email__iexact=email, is_used=False)
                .order_by('-created_at')
                .first()
            )
            if not record:
                return False, '验证码无效或已过期'
            if timezone.now() >= record.expires_at:
                return False, '验证码已过期，请重新获取'
            if record.attempts >= max_attempts:
                return False, '验证码尝试次数过多，请重新获取'
            if record.code != code:
                record.attempts += 1
                record.save(update_fields=['attempts'])
                return False, '验证码错误'
            record.is_used = True
            record.save(update_fields=['is_used'])
            return True, ''
