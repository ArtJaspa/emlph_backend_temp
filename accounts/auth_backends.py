


from django.contrib.auth.backends import ModelBackend
from .models import User
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
import logging

logger = logging.getLogger(__name__)

class JWTAuthFromCookie(JWTAuthentication):
    def authenticate(self, request):
        # Skip if Authorization header exists (prefer headers)
        header = self.get_header(request)
        if header is not None:
            return super().authenticate(request)

        access_token = request.COOKIES.get('access')
        if not access_token:
            logger.debug("No access token in cookies.")
            return None

        try:
            validated_token = self.get_validated_token(access_token)
            user = self.get_user(validated_token)
            logger.debug(f"Authenticated user from cookie: {user}")
            return user, validated_token
        except InvalidToken as e:
            logger.warning(f"Invalid JWT cookie token: {e}")
            return None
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
