from django.contrib import admin
from .models import Task

class CustomTaskAdmin(admin.ModelAdmin):

    list_display = ['id','case','date_assigned','assigned_to']
    list_display_links = ['case','id']
    search_fields = [
        'case__primary_title',
        'case__primary_case_number',
        'assigned_to__email',
        'assigned_to__first_name',
        'assigned_to__last_name',
    ]


admin.site.register(Task,CustomTaskAdmin)
