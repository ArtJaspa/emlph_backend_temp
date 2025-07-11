from django.urls import path
from .views import (
    CivilCodeView
)

urlpatterns = [
    path('civil-code', CivilCodeView.as_view(), name="civil-code")
]
