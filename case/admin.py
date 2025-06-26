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
    list_display = ('id','slug', '__str__')
    list_display_links = ['id','slug']
class CustomRecentAdmin(admin.ModelAdmin):
    list_display = ('id','case', 'user', 'last_viewed','first_viewed')


# Register your models here.
admin.site.register(Case, CustomCaseAdmin)
admin.site.register(PracticeArea)
admin.site.register(ExternalPrecedingCase)
admin.site.register(CaseCitation)
admin.site.register(Keyword)
admin.site.register(CaseSummary)
admin.site.register(RecentlyOpenedCase,CustomRecentAdmin)
