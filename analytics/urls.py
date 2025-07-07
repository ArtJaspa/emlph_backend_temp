from django.urls import path
from .views import (
    SignupMetricsView,
    HighlightMetricsView,
    LoginAndTrafficMetricsView
)


urlpatterns = [
    path('signup-metrics', SignupMetricsView.as_view()),
    path('highlight-metrics', HighlightMetricsView.as_view()),
    path('usage-metrics', LoginAndTrafficMetricsView.as_view())
]
