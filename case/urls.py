from django.urls import path
from .views import (
    CaseDetail,
    CaseStatsView,
    get_total_cases
)

urlpatterns = [
    path('total', get_total_cases),
    path('stats', CaseStatsView.as_view()),
    path('<str:id>', CaseDetail.as_view(), name='case-detail'),
]
