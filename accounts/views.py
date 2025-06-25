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
from rest_framework.permissions import AllowAny, IsAdminUser
from django.utils.timezone import now
from .pagination import UsersPagination
from django.shortcuts import get_object_or_404
from pprint import pprint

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
        self.user.last_login = now()
        self.user.save(update_fields=['last_login'])
        data['is_staff'] = user.is_staff
        data['is_superuser'] = user.is_superuser

        return data
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        # access = response.data.get("access")
        # refresh = response.data.get("refresh")

        # if access:
        #     response.set_cookie(
        #         key="accessToken",
        #         value=access,
        #         max_age=ACCESS_TOKEN_LIFETIME,
        #         httponly=True,
        #         secure=False,  # Use secure=True in production
        #         samesite="None",             # Or 'Strict' / 'None' if needed
        #         path="/",

        #     )

        # if refresh:
        #     response.set_cookie(
        #         key="refreshToken",
        #         value=refresh,
        #         max_age=REFRESH_TOKEN_LIFETIME,
        #         httponly=True,
        #         secure=False,
        #         samesite="None",
        #         path="/",

        #     )

        return response


class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        # access = response.data.get("access")
        # if access:
        #     response.set_cookie(
        #         key="accessToken",
        #         value=access,
        #         max_age=ACCESS_TOKEN_LIFETIME,
        #         httponly=True,
        #         secure=False,
        #         samesite="None",
        #         path="/",

        #     )

        return response
class CustomTokenVerifyView(TokenVerifyView):
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LogoutView(APIView):
    def post(self, request):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        # response.delete_cookie('access')
        # response.delete_cookie('refresh')

        #Log logout here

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
    def post(self, request):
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
