from django.urls import path
from .views import (
    CustomTokenObtainPairView,
    CustomTokenRefreshView,
    CustomTokenVerifyView,
    CurrentUserView,
    LogoutView,
    UsersStatsView,
    UsersView,
    SMEView,
    UserUpdateView,
    UserDeactivateView,
    UserActivateView,
    EditProfileView,
    VerifyAdminView

)


urlpatterns = [
    path('login', CustomTokenObtainPairView.as_view()),
    path('refresh', CustomTokenRefreshView.as_view()),
    path('verify', CustomTokenVerifyView.as_view()),
    path('verify-admin', VerifyAdminView.as_view()),
    path('me', CurrentUserView.as_view()),
    path('logout', LogoutView.as_view()),
    path('stats', UsersStatsView.as_view()),
    path('get-users/', UsersView.as_view()),
    path('edit-profile/', EditProfileView.as_view()),
    path('update-user/<int:user_id>',UserUpdateView.as_view()),
    path('deactivate-user/<int:user_id>',UserDeactivateView.as_view()),
    path('activate-user/<int:user_id>',UserActivateView.as_view()),
    path('smes/', SMEView.as_view()),
]
