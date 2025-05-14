from django.contrib import admin
from .models import (
    Case,
    Citation,
    PracticeArea,
    ExternalPrecedingCase,
    RecentlyOpenedCase

        )

class CustomCaseAdmin(admin.ModelAdmin):
    list_display = ('id','slug', '__str__', 'assigned_to')
    list_display_links = ['id','slug']

# Register your models here.
admin.site.register(Case, CustomCaseAdmin)
admin.site.register(Citation)
admin.site.register(PracticeArea)
admin.site.register(ExternalPrecedingCase)
admin.site.register(RecentlyOpenedCase)
