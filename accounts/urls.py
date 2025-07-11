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
    path('login', CustomTokenObtainPairView.as_view(),name="login"),
    path('refresh', CustomTokenRefreshView.as_view(),name="refresh"),
    path('verify', CustomTokenVerifyView.as_view(),name='verify'),
    path('verify-admin', VerifyAdminView.as_view(),name='verify_admin'),
    path('me', CurrentUserView.as_view(),name='me'),
    path('logout', LogoutView.as_view(),name='logout'),
    path('stats', UsersStatsView.as_view(),name='stats'),
    path('get-users/', UsersView.as_view(),name='get-users'),
    path('edit-profile/', EditProfileView.as_view(),name='edit_profile'),
    path('update-user/<int:user_id>',UserUpdateView.as_view(),name='update_user'),
    path('deactivate-user/<int:user_id>',UserDeactivateView.as_view(),name='deactivate_user'),
    path('activate-user/<int:user_id>',UserActivateView.as_view(),name='activate_user'),
    path('smes/', SMEView.as_view(),name='smes'),
]
