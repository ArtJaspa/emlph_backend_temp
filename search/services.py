# services.py
import time
from django.utils import timezone
from django.db.models import F
from .models import SearchLog, PopularSearch

class SearchLogService:
    @staticmethod
    def log_search(request, query, filters=None, result_count=0, execution_time=0):
        """
        Log a search query with all relevant information
        """
        try:
            # Extract user info
            user = request.user if request.user.is_authenticated else None
            ip_address = SearchLogService._get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            session_id = request.session.session_key or ''

            # Create search log
            search_log = SearchLog.objects.create(
                query=query.strip().lower(),  # Normalize query
                user=user,
                ip_address=ip_address,
                user_agent=user_agent,
                filters=filters or {},
                result_count=result_count,
                execution_time=execution_time,
                session_id=session_id
            )

            # Update popular searches asynchronously
            SearchLogService._update_popular_searches(query)

            return search_log

        except Exception as e:
            # Log error but don't break search functionality
            print(f"Error logging search: {e}")
            return None

    @staticmethod
    def log_click(search_log_id, result_id, position):
        """Log when user clicks on a search result"""
        try:
            SearchLog.objects.filter(id=search_log_id).update(
                clicked_result=True,
                clicked_result_id=result_id,
                clicked_result_position=position
            )
        except Exception as e:
            print(f"Error logging click: {e}")

    @staticmethod
    def _get_client_ip(request):
        """Extract client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

    @staticmethod
    def _update_popular_searches(query):
        """Update popular searches count"""
        normalized_query = query.strip().lower()
        popular_search, created = PopularSearch.objects.get_or_create(
            query=normalized_query,
            defaults={'search_count': 1}
        )
        if not created:
            popular_search.search_count = F('search_count') + 1
            popular_search.save(update_fields=['search_count'])
