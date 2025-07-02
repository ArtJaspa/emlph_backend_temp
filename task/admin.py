# from django.contrib import admin
# from .models import Task

# class CustomTaskAdmin(admin.ModelAdmin):

#     list_display = ['id','case','date_assigned','assigned_to']
#     list_display_links = ['case','id']
#     search_fields = [
#         'case__primary_title',
#         'case__primary_case_number',
#         'assigned_to__email',
#         'assigned_to__first_name',
#         'assigned_to__last_name',
#     ]


# admin.site.register(Task,CustomTaskAdmin)

from django.contrib import admin
from django.utils.html import format_html
from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        'case_link', 'assigned_to', 'status_colored',
        'date_assigned', 'last_edited',
        'formatted_duration', 'processing_time',
        'status_issues_display'
    )
    list_filter = ('status', 'date_assigned', 'last_edited')
    search_fields = (
        'case__primary_case_number',
        'case__primary_title',
        'assigned_to__email',
        'assigned_to__first_name',
        'assigned_to__last_name',
    )
    readonly_fields = (
        'date_assigned', 'last_edited',
        'total_duration', 'formatted_duration',
        'processing_time', 'status_issues_display'
    )
    autocomplete_fields = ['case', 'assigned_to']
    ordering = ['-date_assigned']

    fieldsets = (
        ('Assignment Info', {
            'fields': ('case', 'assigned_to', 'status')
        }),
        ('Timing Info', {
            'fields': (
                'date_assigned', 'last_edited',
                'main_start_time', 'main_end_time',
                'start_time', 'end_time',
                'total_duration', 'formatted_duration',
                'processing_time'
            )
        }),
        ('Status Overview', {
            'fields': ('status_issues_display',)
        }),
    )

    def case_link(self, obj):
        return format_html(
            '<a href="/admin/case/case/{}/change/">{}</a>',
            obj.case.pk, obj.case.primary_case_number
        )
    case_link.short_description = "Case"

    def status_colored(self, obj):
        color_map = {
            'onhold': 'gray',
            'processing': 'orange',
            'assigned': 'blue',
            'complete': 'green'
        }
        return format_html(
            '<b style="color:{};">{}</b>',
            color_map.get(obj.status, 'black'),
            obj.get_status_display()
        )
    status_colored.short_description = "Status"

    def formatted_duration(self, obj):
        if obj.total_duration:
            total = obj.total_duration
            hours, remainder = divmod(total.total_seconds(), 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{int(hours):02}:{int(minutes):02}:{int(seconds):02}"
        return "-"
    formatted_duration.short_description = "Duration (h:m:s)"

    def processing_time(self, obj):
        return obj.get_processing_time() or "-"
    processing_time.short_description = "Processed Time"

    def status_issues_display(self, obj):
        issues = obj.get_status_overview()
        if "Complete" in issues:
            return format_html('<span style="color:green;">Complete</span>')
        return format_html(
            "<ul>{}</ul>",
            format_html("".join(f"<li style='color:red;'>{i}</li>" for i in issues))
        )
    status_issues_display.short_description = "Case Completeness Check"
