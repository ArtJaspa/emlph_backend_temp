from django.shortcuts import render
from django.conf import settings
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenVerifyView,
    TokenRefreshView
)

from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import authenticate
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser
from django.utils.timezone import now
from .pagination import UsersPagination
from django.shortcuts import get_object_or_404
from .auth_backends import JWTAuthFromCookie
from logs.models import LoginLog

from .serializers import (
    CurrentUserSerializer,
    UserSerializer,
    EditProfileSerializer
)

from .models import (
    User
)

from datetime import timedelta
from django.conf import settings

ACCESS_TOKEN_LIFETIME = int(getattr(settings, "SIMPLE_JWT", {}).get("ACCESS_TOKEN_LIFETIME", timedelta(minutes=5)).total_seconds())
REFRESH_TOKEN_LIFETIME = int(getattr(settings, "SIMPLE_JWT", {}).get("REFRESH_TOKEN_LIFETIME", timedelta(days=1)).total_seconds())


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user

        # Update last_login
        user.last_login = now()
        user.save(update_fields=['last_login'])

        request = self.context.get("request")
        ip_address = request.META.get("REMOTE_ADDR") if request else None
        user_agent = request.META.get("HTTP_USER_AGENT") if request else None

        # Log login event
        LoginLog.objects.create(user=user, ip_address=ip_address, user_agent=user_agent)

        data['is_staff'] = user.is_staff
        data['is_superuser'] = user.is_superuser
        return data
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.user
        refresh = RefreshToken.for_user(user)

        # Update last login
        user.last_login = now()
        user.save(update_fields=['last_login'])

        # Log login event
        request_obj = self.request
        ip_address = request_obj.META.get("REMOTE_ADDR")
        user_agent = request_obj.META.get("HTTP_USER_AGENT")
        LoginLog.objects.create(user=user, ip_address=ip_address, user_agent=user_agent)

        response = Response({
            'is_staff': user.is_staff,
            'is_superuser': user.is_superuser,
        }, status=status.HTTP_200_OK)

        # Set HttpOnly cookies
        response.set_cookie(
            key='access',
            value=str(refresh.access_token),
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite='Lax',
            max_age=int(settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'].total_seconds())
        )
        response.set_cookie(
            key='refresh',
            value=str(refresh),
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite='Lax',
            max_age=int(settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'].total_seconds())
        )

        return response


class CustomTokenRefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request, *args, **kwargs):
        refresh_token = request.COOKIES.get('refresh')

        if not refresh_token:
            return Response({'detail': 'Refresh token missing'}, status=400)

        try:
            token = RefreshToken(refresh_token)
            access_token = str(token.access_token)
        except InvalidToken:
            return Response({'detail': 'Invalid refresh token'}, status=400)

        response = Response(status=200)
        response.set_cookie(
            key='access',
            value=access_token,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite='Lax',
            max_age=int(settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'].total_seconds())
        )
        return response

class CustomTokenVerifyView(TokenVerifyView):
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    authentication_classes = [JWTAuthFromCookie]
    permission_classes = [IsAuthenticated]
    def post(self, request):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie('access')
        response.delete_cookie('refresh')
        return response

class UserUpdateView(APIView):
    permission_classes = [IsAdminUser]
    def patch(self, request, user_id):
        user = get_object_or_404(User, pk = user_id)
        serializer = UserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
class UserDeactivateView(APIView):
    permission_classes = [IsAdminUser]
    def patch(self, request, user_id):
        user = get_object_or_404(User, id = user_id)
        user.is_active = False
        user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

class UserActivateView(APIView):
    permission_classes = [IsAdminUser]
    def patch(self, request, user_id):
        user = get_object_or_404(User, id = user_id)
        user.is_active = True
        user.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

class VerifyAdminView(APIView):
    def get(self, request):
        if request.user.is_superuser:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'error':'Not an admin'}, status=status.HTTP_400_BAD_REQUEST)


class UsersView(APIView):
    pagination_class = UsersPagination
    def get(self, request):
        queryset = User.objects.filter(is_staff=False).order_by('pk')
        paginator = self.pagination_class()
        paginated_users = paginator.paginate_queryset(queryset,request)
        serializer = UserSerializer(paginated_users, many=True)
        return paginator.get_paginated_response(serializer.data)

class SMEView(APIView):
    pagination_class = UsersPagination
    def get(self, request):
        queryset = User.objects.filter(is_staff=True).order_by('pk')
        paginator = self.pagination_class()
        paginated_users = paginator.paginate_queryset(queryset,request)
        serializer = UserSerializer(paginated_users, many=True)
        return paginator.get_paginated_response(serializer.data)


class EditProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        user = request.user
        serializer = EditProfileSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Profile updated successfully", "user": serializer.data})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CurrentUserView(APIView):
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
