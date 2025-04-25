from django.urls import path
from .views import (
    CaseDetail,
    CaseStatsView,
    get_total_cases,
    add_new_ref_citation
)

urlpatterns = [
    path('total', get_total_cases),
    path('stats', CaseStatsView.as_view()),
    path('<str:id>', CaseDetail.as_view(), name='case-detail'),
    path('<str:case_id>/add-new-citation', add_new_ref_citation),

]
