# admin.py
from django.contrib import admin
from django.core.mail import send_mail
from .models import ContactMessage

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'responded', 'created_at')
    readonly_fields = ('name', 'email', 'message', 'created_at')
    fields = ('name', 'email', 'message', 'reply', 'responded', 'created_at')

    def save_model(self, request, obj, form, change):
        if 'reply' in form.changed_data and obj.reply and not obj.responded:
            # Send email reply
            send_mail(
                subject="Re: Your message to EmpowerLawPH",
                message=obj.reply,
                from_email='empowerlawph8@gmail.com',
                recipient_list=[obj.email],
            )
            obj.responded = True
        super().save_model(request, obj, form, change)
