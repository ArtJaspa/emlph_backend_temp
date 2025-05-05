from django.urls import path

from highlight.views import HighlightsView, delete_note

urlpatterns = [
    path('<int:highlight_id>', HighlightsView.as_view()),
    path('<int:highlight_id>/delete_note', delete_note)
]
