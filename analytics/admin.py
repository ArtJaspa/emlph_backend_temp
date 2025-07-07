# analytics/admin.py
from django.contrib import admin
from .models import ApiLog
from django.utils.html import format_html
from django.utils.timezone import localtime


@admin.register(ApiLog)
class ApiLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'method', 'colored_path', 'ip_address', 'local_timestamp')
    list_filter = ('method', 'path', 'timestamp')
    search_fields = ('path', 'ip')
    readonly_fields = ('method', 'path', 'ip', 'timestamp')
    ordering = ('-timestamp',)
    date_hierarchy = 'timestamp'
    list_per_page = 15

    def colored_path(self, obj):
        color = {
            'GET': 'green',
            'POST': 'blue',
            'PUT': 'orange',
            'DELETE': 'red',
        }.get(obj.method, 'gray')

        return format_html(
            '<span style="color:{};">{}</span>',
            color,
            obj.path
        )
    colored_path.short_description = 'Path'

    def ip_address(self, obj):
        return obj.ip or '—'
    ip_address.short_description = 'IP Address'

    def local_timestamp(self, obj):
        return localtime(obj.timestamp).strftime("%Y-%m-%d %H:%M:%S")
    local_timestamp.short_description = 'Local Timestamp'

    def has_add_permission(self, request):
        return False  # prevent manual additions

    def has_change_permission(self, request, obj=None):
        return False  # make the model read-only

    def has_delete_permission(self, request, obj=None):
        return True  # allow deleting old logs if needed
