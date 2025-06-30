from django.contrib import admin

from .models import SearchLog

@admin.register(SearchLog)
class SearchLogAdmin(admin.ModelAdmin):
    list_display = ('query', 'user', 'created_at', 'ip_address')
    search_fields = ('query', 'user__username')
    list_filter = ('created_at',)
