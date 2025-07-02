from django.contrib import admin
from .models import Statute
from django.utils.text import slugify



@admin.register(Statute)
class StatuteAdmin(admin.ModelAdmin):
    list_display = (
        'short_name', 'republic_act_no', 'code_type', 'jurisdiction',
        'enactment_date', 'status'
    )
    list_filter = ('code_type', 'status', 'jurisdiction')
    search_fields = ('title', 'republic_act_no', 'short_name', 'description')
    ordering = ('-enactment_date',)
    date_hierarchy = 'enactment_date'

    # Make slug auto-generate in admin
    prepopulated_fields = {"slug": ("short_name",)}

    # Group fields into logical sections
    fieldsets = (
        ("Identification", {
            "fields": ("id", "slug", "title", "short_name", "republic_act_no"),
        }),
        ("Classification", {
            "fields": ("code_type", "status", "subject_areas", "jurisdiction"),
        }),
        ("Dates", {
            "fields": ("enactment_date", "effective_date"),
        }),
        ("Source & Body", {
            "fields": ("enacting_body", "full_text_url"),
        }),
        ("Content", {
            "fields": ("description","raw_xml"),

        }),
    )

    # To avoid slug collisions or missing slugs
    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug = slugify(obj.short_name or obj.title or obj.republic_act_no)
        super().save_model(request, obj, form, change)

    # JSON field rendered better (for modern admin usage)
    def formfield_for_dbfield(self, db_field, **kwargs):
        from django.forms import Textarea
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        if db_field.name == 'subject_areas':
            formfield.widget = Textarea(attrs={'rows': 4, 'cols': 60})
        return formfield
