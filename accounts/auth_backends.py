from django.contrib.auth.backends import ModelBackend
from .models import User

class RoleBasedAuthBackend(ModelBackend):
        def authenticate(self, request, username=None, password=None, **kwargs):
            if not username or not password:
                return None

            if '@' in username:
                try:
                    user = User.objects.get(email=username)
                except User.DoesNotExist:
                    return None
            else:
                try:
                    user = User.objects.get(username=username)
                except User.DoesNotExist:
                    return None
            if user.check_password(password):
                return user

            return None
