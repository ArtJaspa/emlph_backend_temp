from django.contrib import admin
from django.utils.html import format_html
from .models import LoginLog, SearchLog


@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'timestamp', 'short_ip', 'short_user_agent')
    list_filter = ('user', 'timestamp')
    search_fields = ('user__email', 'ip_address', 'user_agent')
    readonly_fields = ('user', 'ip_address', 'user_agent', 'timestamp')
    ordering = ('-timestamp',)

    def short_ip(self, obj):
        return obj.ip_address or 'N/A'
    short_ip.short_description = 'IP Address'

    def short_user_agent(self, obj):
        if obj.user_agent:
            return obj.user_agent[:60] + "..." if len(obj.user_agent) > 60 else obj.user_agent
        return "N/A"
    short_user_agent.short_description = "User Agent"


@admin.register(SearchLog)
class SearchLogAdmin(admin.ModelAdmin):
    list_display = ('query_excerpt', 'user_display', 'created_at', 'ip_address')
    list_filter = ('created_at',)
    search_fields = ('query', 'user__email', 'ip_address')
    readonly_fields = ('user', 'query', 'ip_address', 'created_at')
    ordering = ('-created_at',)

    def query_excerpt(self, obj):
        return obj.query[:50] + "..." if len(obj.query) > 50 else obj.query
    query_excerpt.short_description = "Search Query"

    def user_display(self, obj):
        return obj.user.email if obj.user else "Anonymous"
    user_display.short_description = "User"
