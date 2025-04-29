from django.urls import path
from .views import (
    CustomTokenObtainPairView,
    CustomTokenRefreshView,
    CustomTokenVerifyView,
    CurrentUserView,
    LogoutView,
    UsersStatsView
)


urlpatterns = [
    path('login', CustomTokenObtainPairView.as_view()),
    path('refresh', CustomTokenRefreshView.as_view()),
    path('verify', CustomTokenVerifyView.as_view()),
    path('me', CurrentUserView.as_view()),
    path('logout', LogoutView.as_view()),
    path('stats', UsersStatsView.as_view())
]
