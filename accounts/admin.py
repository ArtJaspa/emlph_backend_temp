# from django.contrib import admin
# from django.contrib.sessions.models import Session
# from logs.models import LoginLog



# from .models import User

# class CustomUserAdmin(admin.ModelAdmin):
#     search_fields=['first_name','last_name','email']
#     list_display=['id','first_name','last_name','email']


# admin.site.register(User, CustomUserAdmin)
# admin.site.register(Session)
# admin.site.register(LoginLog)

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    model = User
    ordering = ("email",)
    list_per_page = 15
    list_display = (
        "profile_image_thumb",
        "email", "full_name", "occupation", "company", "is_online_display",
        "is_active", "is_staff", "last_login", "last_activity"
    )
    list_filter = ("occupation", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "first_name", "last_name", "company")
    readonly_fields = ("last_login", "last_activity", "is_online_display", "profile_image_preview")

    fieldsets = (
        (_("Login Credentials"), {"fields": ("email", "password")}),
        (_("Personal Info"), {
            "fields": (
                "first_name", "last_name", "occupation", "company", "profile_image", "profile_image_preview"
            )
        }),
        (_("Permissions"), {
            "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")
        }),
        (_("Important Dates"), {"fields": ("last_login", "last_activity")}),
        (_("Status"), {"fields": ("is_online_display",)}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "occupation", "company", "password1", "password2"),
        }),
    )

    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

    full_name.short_description = "Full Name"

    def is_online_display(self, obj):
        color = "green" if obj.is_online else "gray"
        return format_html(
            '<b style="color: {};">{}</b>',
            color,
            "Online" if obj.is_online else "Offline"
        )
    is_online_display.short_description = "Online Status"

    def profile_image_preview(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="60" style="border-radius: 6px;" />', obj.profile_image.url)
        return "No image"
    profile_image_preview.short_description = "Profile Image Preview"

    def profile_image_thumb(self, obj):
            if obj.profile_image:
                return format_html('<img src="{}" width="32" height="32" style="border-radius: 50%;" />', obj.profile_image.url)
            return "-"
    profile_image_thumb.short_description = "Image"
    profile_image_thumb.allow_tags = True
