from django.urls import path
from .views import (
    CaseDetail,
    CaseStatsView,
    get_total_cases,
    add_new_ref_citation,
    add_practice_area,
    remove_practice_area
)

urlpatterns = [
    path('total', get_total_cases),
    path('stats', CaseStatsView.as_view()),
    path('<str:id>', CaseDetail.as_view(), name='case-detail'),
    path('<str:case_id>/add-new-citation', add_new_ref_citation),
    path('<str:case_id>/add-practice-area', add_practice_area),
    path('<str:case_id>/remove-practice-area', remove_practice_area),


]
