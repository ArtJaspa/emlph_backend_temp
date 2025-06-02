from django.urls import path
from .views import (
    SignupMetricsView,
    HighlightMetricsView
)


urlpatterns = [
    path('signup-metrics', SignupMetricsView.as_view()),
    path('highlight-metrics', HighlightMetricsView.as_view()),
]
