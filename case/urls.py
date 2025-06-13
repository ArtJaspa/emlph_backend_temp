from django.urls import path
from .views import (
    CaseStatsView,
    get_total_cases,
    add_new_ref_citation,
    # add_practice_area,
    # remove_practice_area,
    PrecedingCasesView,
    CaseView,
    CaseMetadataView,
    CaseCitationsView,
    CaseSummaryView,
    update_fallo,
    update_opinion,
    update_motion,
    get_ponentes,
    update_citation_ref,
    RecentlyOpenedCasesView,
    MyAnnotationsView,
    PracticeAreaView,
    BookmarkCaseView,
    MostSearchedCaseView,
    CitationAnalysisView,
    KeywordsView
)
from highlight.views import HighlightsView

urlpatterns = [
    path('', CaseView.as_view()),
    path('ponentes', get_ponentes),
    path('total', get_total_cases),
    path('stats', CaseStatsView.as_view()),
    path('history', RecentlyOpenedCasesView.as_view()),
    path('annotations', MyAnnotationsView.as_view()),
    path('bookmarked', BookmarkCaseView.as_view()),
    path('most-searched', MostSearchedCaseView.as_view()),
    path('keywords', KeywordsView.as_view()),

    path('<str:slug_or_id>', CaseView.as_view(), name='case-detail'),
    path('<str:case_id>/summary', CaseSummaryView.as_view(), name='case-summary'),
    path('<str:case_id>/citation-analysis', CitationAnalysisView.as_view(), name='case-citation-analysis'),
    path('<str:case_id>/bookmark', BookmarkCaseView.as_view(), name='case-summary'),
    path('<str:slug_or_id>/metadata', CaseMetadataView.as_view(), name='case-metadata'),
    path('<str:slug_or_id>/citations', CaseCitationsView.as_view(), name='case-citations'),
    path('<str:case_id>/preceding_cases', PrecedingCasesView.as_view()),
    path('<str:case_id>/add-new-citation', add_new_ref_citation),
    path('<str:case_id>/add-practice-area', PracticeAreaView.as_view()),
    path('<str:case_id>/remove-practice-area', PracticeAreaView.as_view()),
    path('<str:case_id>/highlights', HighlightsView.as_view()),
    path('<str:case_id>/update-fallo', update_fallo),
    path('<str:case_id>/update-opinion', update_opinion),
    path('<str:case_id>/update-pending-incident', update_motion),
    path('<str:case_id>/add-document-id', update_citation_ref),
    path('<str:case_id>/update-citation-treatment', update_citation_ref),
    path('<str:case_id>/update-citation-type', update_citation_ref),


]
