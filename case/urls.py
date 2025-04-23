from django.urls import path
from .views import (
    CaseDetail,
    get_total_cases
)

urlpatterns = [
    path('total', get_total_cases),
    path('<str:id>', CaseDetail.as_view(), name='case-detail'),
]
