from django.shortcuts import render
from django.conf import settings
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenVerifyView,
    TokenRefreshView
)

from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import authenticate
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.utils.timezone import now

from .serializers import (
    CurrentUserSerializer
)

from .models import (
    User
)

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        self.user.last_login = now()
        self.user.save(update_fields=['last_login'])
        data['is_staff'] = user.is_staff

        return data
class CustomTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        return response

class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args,**kwargs ):
        response = super().post(request,*args, **kwargs)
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
