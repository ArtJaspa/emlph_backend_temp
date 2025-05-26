from django.contrib import admin
from .models import (
    Case,
    PracticeArea,
    ExternalPrecedingCase,
    RecentlyOpenedCase,
    CaseCitation

        )

class CustomCaseAdmin(admin.ModelAdmin):
    list_display = ('id','slug', '__str__', 'assigned_to')
    list_display_links = ['id','slug']
class CustomRecentAdmin(admin.ModelAdmin):
    list_display = ('id','case', 'user', 'last_viewed','first_viewed')


# Register your models here.
admin.site.register(Case, CustomCaseAdmin)
admin.site.register(PracticeArea)
admin.site.register(ExternalPrecedingCase)
admin.site.register(CaseCitation)
admin.site.register(RecentlyOpenedCase,CustomRecentAdmin)
