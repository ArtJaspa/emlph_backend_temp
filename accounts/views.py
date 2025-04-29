from django.shortcuts import render
from django.conf import settings
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenVerifyView,
    TokenRefreshView
)

from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import authenticate
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import (
    CurrentUserSerializer
)

from .models import (
    User
)

class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        # if response.status_code == 200:
        #     access_token = response.data.get('access')
        #     refresh_token = response.data.get('refresh')

        #     response.set_cookie(
        #         'access', access_token,
        #         max_age =settings.AUTH_COOKIE_ACCESS_MAX_AGE,
        #         httponly=settings.AUTH_COOKIE_HTTP_ONLY,
        #         secure=settings.AUTH_COOKIE_SECURE,
        #         path=settings.AUTH_COOKIE_PATH,
        #         samesite=settings.AUTH_COOKIE_SAMESITE
        #         )

        #     response.set_cookie(
        #         'refresh', refresh_token,
        #         max_age =settings.AUTH_COOKIE_REFRESH_MAX_AGE,
        #         httponly=settings.AUTH_COOKIE_HTTP_ONLY,
        #         secure=settings.AUTH_COOKIE_SECURE,
        #         path=settings.AUTH_COOKIE_PATH,
        #         samesite=settings.AUTH_COOKIE_SAMESITE

                # )
        #log user here
        return response

class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args,**kwargs ):
        # refresh_token = request.COOKIES.get('refresh')

        # if refresh_token:
        #     request.data['refresh'] = refresh_token
        response = super().post(request,*args, **kwargs)
        # if response.status_code == 200:
        #     access_token = response.data.get('access')
        #     response.set_cookie(
        #         'access', access_token,
        #         max_age =settings.AUTH_COOKIE_ACCESS_MAX_AGE,
        #         httponly=settings.AUTH_COOKIE_HTTP_ONLY,
        #         secure=settings.AUTH_COOKIE_SECURE,
        #         path=settings.AUTH_COOKIE_PATH,
        #         samesite=settings.AUTH_COOKIE_SAMESITE

        #         )
        return response
class CustomTokenVerifyView(TokenVerifyView):
    def post(self, request, *args, **kwargs):
        # access_token = request.COOKIES.get('access')

        # if access_token:
        #     request.data['token'] = access_token

        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    def post(self, request):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        # response.delete_cookie('access')
        # response.delete_cookie('refresh')

        #Log logout here

        return response


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        user = request.user
        serializer = CurrentUserSerializer(user)
        return Response(serializer.data, status = status.HTTP_200_OK)
class UsersStatsView(APIView):
    def get(self, request):
        users = User.objects.all()
        total = users.count()
        public_users_count = users.filter(is_staff = False).count()
        staffs_count = users.filter(is_staff = True).count()
        active_public_users = users.filter(is_staff = False, is_active = True).count()
        inactive_public_users =  users.filter(is_staff = False, is_active = False).count()
        active_staff = users.filter(is_staff = True, is_active = True).count()
        inactive_staff =  users.filter(is_staff = True, is_active = False).count()

        stats = {
            "total_users":total,
            "total_public_users":public_users_count,
            "total_staffs" :staffs_count,
            "active_public_users":active_public_users,
            "inactive_public_users":inactive_public_users,
            "active_staff":active_staff,
            "inactive_staff":inactive_staff
        }
        return Response(stats, status=status.HTTP_200_OK)
