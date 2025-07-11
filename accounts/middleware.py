import datetime
from django.utils.deprecation import MiddlewareMixin
from django.utils.timezone import now
from .models import User


class UpdateLastActivityMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.user.is_authenticated:
            User.objects.filter(pk=request.user.pk).update(last_activity=now())
