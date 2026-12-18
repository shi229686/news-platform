from django.contrib import admin

from .models import OperationLog, SensitiveWord
from .services import invalidate_sensitive_words


@admin.register(SensitiveWord)
class SensitiveWordAdmin(admin.ModelAdmin):
    list_display = ('word', 'created_at')
    search_fields = ('word',)
    ordering = ('-created_at',)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        invalidate_sensitive_words()

    def delete_model(self, request, obj):
        super().delete_model(request, obj)
        invalidate_sensitive_words()

    def delete_queryset(self, request, queryset):
        super().delete_queryset(request, queryset)
        invalidate_sensitive_words()


@admin.register(OperationLog)
class OperationLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'action_type', 'target_type', 'target_id', 'created_at')
    list_filter = ('action_type', 'target_type', 'created_at')
    search_fields = ('detail', 'user__username')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    list_select_related = ('user',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
