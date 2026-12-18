from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from content_control.services import log_operation

from .models import EmailVerificationCode, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'status', 'can_submit', 'can_comment',
                    'is_staff', 'date_joined', 'last_login')
    list_filter = ('status', 'can_submit', 'can_comment', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email')
    list_per_page = 50
    fieldsets = UserAdmin.fieldsets + (
        ('额外信息', {'fields': ('avatar', 'status', 'can_submit', 'can_comment', 'phone')}),
    )

    def save_model(self, request, obj, form, change):
        if change:
            previous = User.objects.filter(pk=obj.pk).values(
                'status', 'can_submit', 'can_comment').first() or {}
            changes = []
            if previous.get('status') != obj.status:
                changes.append(f"状态 {previous.get('status')} -> {obj.status}")
            if previous.get('can_submit') != obj.can_submit:
                changes.append(f"投稿权限 {'开' if obj.can_submit else '关'}")
            if previous.get('can_comment') != obj.can_comment:
                changes.append(f"评论权限 {'开' if obj.can_comment else '关'}")
            if changes:
                log_operation(request.user, 'update', 'user', obj.pk, '；'.join(changes))
                self._notify(request, obj, changes)
        super().save_model(request, obj, form, change)

    @staticmethod
    def _notify(request, obj, changes):
        try:
            from interaction.models import Notification
            Notification.objects.create(
                user=obj,
                type='permission_change' if any('权限' in c for c in changes) else 'account_action',
                title='账号状态变更',
                content='管理员调整了你的账号设置：' + '；'.join(changes),
            )
        except Exception:
            pass


@admin.register(EmailVerificationCode)
class EmailVerificationCodeAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'code', 'is_used', 'attempts', 'expires_at', 'created_at')
    list_filter = ('is_used', 'created_at')
    search_fields = ('email',)
    readonly_fields = ('email', 'code', 'attempts', 'created_at', 'expires_at', 'is_used')
    ordering = ('-created_at',)
    list_per_page = 50
