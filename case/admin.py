# from django.contrib import admin
# from .models import (
#     Case,
#     PracticeArea,
#     ExternalPrecedingCase,
#     RecentlyOpenedCase,
#     CaseCitation,
#     Keyword,
#     CaseSummary
# )

# class CustomCaseAdmin(admin.ModelAdmin):
#     list_display = ('id', 'slug', '__str__', 'truncated_primary_title')
#     list_display_links = ['id', 'slug']
#     search_fields = ['primary_title', 'primary_case_number', 'full_text', 'decision_date']

#     def truncated_primary_title(self, obj):
#         return (obj.primary_title[:50] + '...') if len(obj.primary_title) > 50 else obj.primary_title

#     truncated_primary_title.short_description = 'Primary Title'

# class CustomRecentAdmin(admin.ModelAdmin):
#     list_display = ('id', 'case', 'user', 'last_viewed', 'first_viewed')

# # Register your models here
# admin.site.register(Case, CustomCaseAdmin)
# admin.site.register(PracticeArea)
# admin.site.register(ExternalPrecedingCase)
# admin.site.register(CaseCitation)
# admin.site.register(Keyword)
# admin.site.register(CaseSummary)
# admin.site.register(RecentlyOpenedCase, CustomRecentAdmin)
from django.contrib import admin
from .models import (
    PracticeArea, Case, CaseCitation, RecentlyOpenedCase,
    ExternalPrecedingCase, Keyword, CaseSummary
)

# Inline models
class KeywordInline(admin.TabularInline):
    model = Keyword
    extra = 1

class CaseSummaryInline(admin.StackedInline):
    model = CaseSummary
    can_delete = False
    max_num = 1

class CaseCitationInline(admin.TabularInline):
    model = CaseCitation
    fk_name = 'citing_case'
    extra = 1
    autocomplete_fields = ['cited_case']

class ExternalPrecedingCaseInline(admin.StackedInline):
    model = ExternalPrecedingCase
    extra = 0

# Admin for PracticeArea
@admin.register(PracticeArea)
class PracticeAreaAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


# Admin for Case
@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = (
        'primary_case_number', 'decision_date', 'status',
        'ponente', 'division', 'views', 'download_count'
    )
    list_filter = ('status', 'decision_date', 'practice_areas')
    search_fields = (
        'primary_case_number', 'primary_title',
        'ponente', 'division', 'identification'
    )
    list_per_page=8
    prepopulated_fields = {'slug': ('primary_case_number',)}
    autocomplete_fields = ['preceding_case', 'practice_areas', 'bookmarked_by', 'downloaded_by']
    readonly_fields = ('uuid', 'migrated_at', 'updated_at', 'views', 'download_count')
    inlines = [KeywordInline, CaseCitationInline, ExternalPrecedingCaseInline, CaseSummaryInline]
    readonly_fields = ('id', 'uuid', 'migrated_at', 'updated_at', 'views', 'download_count')

    fieldsets = (
        ('Case Information', {
            'fields': (
                'id', 'uuid', 'slug', 'publication', 'identification',
                'primary_title', 'primary_case_number', 'decision_date', 'full_text'
            )
        }),
        ('Details', {
            'fields': (
                'ponente', 'division', 'practice_areas', 'motion', 'opinion',
                'fallo', 'raw_xml'
            )
        }),
        ('Case Relations', {
            'fields': (
                'preceding_case', 'relationship_to_preceding_case',
            )
        }),
        ('User Tracking', {
            'fields': (
                'bookmarked_by', 'downloaded_by',
            )
        }),
        ('Status & Metadata', {
            'fields': (
                'status', 'is_linked', 'is_assigned',
                'views', 'download_count', 'migrated_at', 'updated_at'
            )
        }),
    )

    actions = ['mark_as_live', 'mark_as_onhold']

    def mark_as_live(self, request, queryset):
        updated = queryset.update(status='live')
        self.message_user(request, f"{updated} case(s) marked as LIVE.")
    mark_as_live.short_description = "Mark selected cases as LIVE"

    def mark_as_onhold(self, request, queryset):
        updated = queryset.update(status='onhold')
        self.message_user(request, f"{updated} case(s) marked as ONHOLD.")
    mark_as_onhold.short_description = "Mark selected cases as ONHOLD"


# Admin for CaseCitation
@admin.register(CaseCitation)
class CaseCitationAdmin(admin.ModelAdmin):
    list_display = ('citing_case', 'cited_case', 'treatment', 'citation_type', 'created_at')
    list_filter = ('treatment', 'citation_type')
    search_fields = ('ref_text',)
    autocomplete_fields = ['citing_case', 'cited_case']


# Admin for RecentlyOpenedCase
@admin.register(RecentlyOpenedCase)
class RecentlyOpenedCaseAdmin(admin.ModelAdmin):
    list_display = ('user', 'case', 'first_viewed', 'last_viewed')
    search_fields = ('case__primary_case_number', 'user__username')
    autocomplete_fields = ['user', 'case']


# Admin for ExternalPrecedingCase
@admin.register(ExternalPrecedingCase)
class ExternalPrecedingCaseAdmin(admin.ModelAdmin):
    list_display = ('primary_case_number', 'decision_date', 'ponente', 'related_case')
    search_fields = ('primary_case_number', 'primary_title')
    autocomplete_fields = ['related_case']


# Admin for Keyword (optional, since handled inline)
@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display = ('text', 'case')
    search_fields = ('text',)
    autocomplete_fields = ['case']


# Admin for CaseSummary (optional, since handled inline)
@admin.register(CaseSummary)
class CaseSummaryAdmin(admin.ModelAdmin):
    list_display = ('case',)
    search_fields = ('general', 'key_facts', 'legal_issues', 'decision')
    autocomplete_fields = ['case']
