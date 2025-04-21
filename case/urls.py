from django.urls import path
from .views import CaseDetail

urlpatterns = [
    path('<str:id>', CaseDetail.as_view(), name='case-detail'),
]
