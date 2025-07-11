
# analytics.py
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from .models import SearchLog, PopularSearch

class SearchAnalytics:
    @staticmethod
    def get_popular_searches(limit=10, days=30):
        """Get popular searches in the last N days"""
        since_date = timezone.now() - timedelta(days=days)
        return PopularSearch.objects.filter(
            last_searched__gte=since_date
        ).order_by('-search_count')[:limit]

    @staticmethod
    def get_search_stats(days=30):
        """Get search statistics"""
        since_date = timezone.now() - timedelta(days=days)

        logs = SearchLog.objects.filter(timestamp__gte=since_date)

        return {
            'total_searches': logs.count(),
            'unique_queries': logs.values('query').distinct().count(),
        }
