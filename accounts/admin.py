from django.contrib import admin
from django.contrib.sessions.models import Session
from logs.models import LoginLog



from .models import User

class CustomUserAdmin(admin.ModelAdmin):
    search_fields=['first_name','last_name','email']
    list_display=['id','first_name','last_name','email']


admin.site.register(User, CustomUserAdmin)
admin.site.register(Session)
admin.site.register(LoginLog)
