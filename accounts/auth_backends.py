from django.contrib.auth.backends import ModelBackend
from .models import User
from rest_framework_simplejwt.authentication import JWTAuthentication

class JWTAuthFromCookie(JWTAuthentication):
    def authenticate(self, request):
        access_token = request.COOKIES.get('access')
        if access_token is None:
            return None
        validated_token = self.get_validated_token(access_token)
        return self.get_user(validated_token), validated_token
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
