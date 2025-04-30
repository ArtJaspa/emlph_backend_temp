from django.contrib import admin
from .models import (
    Case,
    Citation,
    PracticeArea,

        )

class CustomCaseAdmin(admin.ModelAdmin):
    list_display = ('id', '__str__', 'assigned_to')

# Register your models here.
admin.site.register(Case, CustomCaseAdmin)
admin.site.register(Citation)
admin.site.register(PracticeArea)
