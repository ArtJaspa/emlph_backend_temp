from django.contrib import admin
from .models import (
    PracticeArea, Case, CaseCitation, RecentlyOpenedCase,
    ExternalPrecedingCase, Keyword, CaseSummary
)

# Optional: Inline for CaseSummary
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


@admin.register(PracticeArea)
class PracticeAreaAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = (
        'id','slug','primary_case_number', 'decision_date', 'status',
        'ponente', 'division', 'views', 'download_count'
    )
    list_filter = ('status', 'decision_date', 'practice_areas')
    search_fields = (
        'primary_case_number', 'primary_title',
        'ponente', 'division', 'identification'
    )
    list_per_page = 8
    prepopulated_fields = {'slug': ('primary_case_number',)}
    autocomplete_fields = ['preceding_case', 'practice_areas', 'bookmarked_by', 'downloaded_by']
    readonly_fields = ('id', 'uuid', 'migrated_at', 'updated_at', 'views', 'download_count')
    inlines = [CaseCitationInline, ExternalPrecedingCaseInline, CaseSummaryInline]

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
        ('Keywords', {
            'fields': ('keywords',)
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


@admin.register(CaseCitation)
class CaseCitationAdmin(admin.ModelAdmin):
    list_display = ('citing_case', 'cited_case', 'treatment', 'citation_type', 'created_at')
    list_filter = ('treatment', 'citation_type')
    search_fields = ('ref_text',)
    autocomplete_fields = ['citing_case', 'cited_case']


@admin.register(RecentlyOpenedCase)
class RecentlyOpenedCaseAdmin(admin.ModelAdmin):
    list_display = ('user', 'case', 'first_viewed', 'last_viewed')
    search_fields = ('case__primary_case_number', 'user__username')
    autocomplete_fields = ['user', 'case']


@admin.register(ExternalPrecedingCase)
class ExternalPrecedingCaseAdmin(admin.ModelAdmin):
    list_display = ('primary_case_number', 'decision_date', 'ponente', 'related_case')
    search_fields = ('primary_case_number', 'primary_title')
    autocomplete_fields = ['related_case']


@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display = ('text',)
    search_fields = ('text',)


@admin.register(CaseSummary)
class CaseSummaryAdmin(admin.ModelAdmin):
    list_display = ('case',)
    search_fields = ('general', 'key_facts', 'legal_issues', 'decision')
    autocomplete_fields = ['case']
