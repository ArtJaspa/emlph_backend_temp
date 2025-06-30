from django.contrib import admin
from .models import (
    Case,
    PracticeArea,
    ExternalPrecedingCase,
    RecentlyOpenedCase,
    CaseCitation,
    Keyword,
    CaseSummary
)

class CustomCaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'slug', '__str__', 'truncated_primary_title')
    list_display_links = ['id', 'slug']
    search_fields = ['primary_title', 'primary_case_number', 'full_text', 'decision_date']

    def truncated_primary_title(self, obj):
        return (obj.primary_title[:50] + '...') if len(obj.primary_title) > 50 else obj.primary_title

    truncated_primary_title.short_description = 'Primary Title'

class CustomRecentAdmin(admin.ModelAdmin):
    list_display = ('id', 'case', 'user', 'last_viewed', 'first_viewed')

# Register your models here
admin.site.register(Case, CustomCaseAdmin)
admin.site.register(PracticeArea)
admin.site.register(ExternalPrecedingCase)
admin.site.register(CaseCitation)
admin.site.register(Keyword)
admin.site.register(CaseSummary)
admin.site.register(RecentlyOpenedCase, CustomRecentAdmin)
