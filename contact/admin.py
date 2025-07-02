# # admin.py
# from django.contrib import admin
# from django.core.mail import send_mail
# from .models import ContactMessage

# @admin.register(ContactMessage)
# class ContactMessageAdmin(admin.ModelAdmin):
#     list_display = ('name', 'email', 'responded', 'created_at')
#     readonly_fields = ('name', 'email', 'message', 'created_at')
#     fields = ('name', 'email', 'message', 'reply', 'responded', 'created_at')

#     def save_model(self, request, obj, form, change):
#         if 'reply' in form.changed_data and obj.reply and not obj.responded:
#             # Send email reply
#             send_mail(
#                 subject="Re: Your message to EmpowerLawPH",
#                 message=obj.reply,
#                 from_email='empowerlawph8@gmail.com',
#                 recipient_list=[obj.email],
#             )
#             obj.responded = True
#         super().save_model(request, obj, form, change)

from django.contrib import admin
from django.core.mail import send_mail
from django.utils.html import format_html
from django.contrib import messages
from .models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'email', 'short_message',
        'responded_status', 'created_at'
    )
    list_filter = ('responded', 'created_at')
    search_fields = ('name', 'email', 'message')
    readonly_fields = (
        'name', 'email', 'message',
        'created_at', 'responded_status'
    )
    fields = (
        'name', 'email', 'message',
        'reply', 'responded_status', 'responded',
        'created_at'
    )
    ordering = ('-created_at',)

    def short_message(self, obj):
        return (obj.message[:40] + '...') if len(obj.message) > 40 else obj.message
    short_message.short_description = "Message Preview"

    def responded_status(self, obj):
        color = 'green' if obj.responded else 'red'
        label = 'Responded' if obj.responded else 'Pending'
        return format_html('<b style="color:{};">{}</b>', color, label)
    responded_status.short_description = "Status"

    def save_model(self, request, obj, form, change):
        if 'reply' in form.changed_data and obj.reply and not obj.responded:
            try:
                send_mail(
                    subject="Re: Your message to EmpowerLawPH",
                    message=obj.reply,
                    from_email='empowerlawph8@gmail.com',
                    recipient_list=[obj.email],
                )
                obj.responded = True
                self.message_user(
                    request, f"Reply sent successfully to {obj.email}.", messages.SUCCESS
                )
            except Exception as e:
                self.message_user(
                    request, f"Failed to send email: {e}", messages.ERROR
                )
        super().save_model(request, obj, form, change)
