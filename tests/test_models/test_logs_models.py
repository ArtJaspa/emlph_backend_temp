from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
from unittest.mock import patch
import json

from .models import SearchLog, PopularSearch

User = get_user_model()


class SearchLogModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        self.search_log_data = {
            'query': 'constitutional law',
            'user': self.user,
            'ip_address': '192.168.1.1',
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'filters': {'practice_area': 'civil', 'year': '2023'},
            'result_count': 15,
            'execution_time': 0.25,
            'session_id': 'session_12345'
        }

    def test_search_log_creation_with_all_fields(self):
        """Test creating a search log with all fields populated"""
        search_log = SearchLog.objects.create(**self.search_log_data)

        self.assertEqual(search_log.query, 'constitutional law')
        self.assertEqual(search_log.user, self.user)
        self.assertEqual(search_log.ip_address, '192.168.1.1')
        self.assertEqual(search_log.result_count, 15)
        self.assertEqual(search_log.execution_time, 0.25)
        self.assertEqual(search_log.filters, {'practice_area': 'civil', 'year': '2023'})
        self.assertEqual(search_log.session_id, 'session_12345')
        self.assertFalse(search_log.clicked_result)
        self.assertIsNone(search_log.clicked_result_id)
        self.assertIsNone(search_log.clicked_result_position)

    def test_search_log_creation_minimal_fields(self):
        """Test creating a search log with only required fields"""
        minimal_data = {
            'query': 'test query',
            'ip_address': '10.0.0.1',
            'result_count': 5,
            'execution_time': 0.1
        }
        search_log = SearchLog.objects.create(**minimal_data)

        self.assertEqual(search_log.query, 'test query')
        self.assertIsNone(search_log.user)
        self.assertEqual(search_log.ip_address, '10.0.0.1')
        self.assertEqual(search_log.result_count, 5)
        self.assertEqual(search_log.execution_time, 0.1)
        self.assertEqual(search_log.filters, {})  # Default empty dict
        self.assertEqual(search_log.user_agent, '')
        self.assertEqual(search_log.session_id, '')

    def test_search_log_auto_timestamp(self):
        """Test that timestamp is automatically set"""
        with patch('django.utils.timezone.now') as mock_now:
            mock_time = timezone.make_aware(datetime(2023, 1, 1, 12, 0, 0))
            mock_now.return_value = mock_time

            search_log = SearchLog.objects.create(
                query='test',
                ip_address='127.0.0.1',
                result_count=1,
                execution_time=0.1
            )

            self.assertEqual(search_log.timestamp, mock_time)

    def test_search_log_str_method(self):
        """Test the string representation of SearchLog"""
        search_log = SearchLog.objects.create(**self.search_log_data)
        expected_str = f"Search: 'constitutional law' at {search_log.timestamp}"
        self.assertEqual(str(search_log), expected_str)

    def test_search_log_ip_address_validation(self):
        """Test IP address field validation"""
        valid_ips = [
            '192.168.1.1',
            '10.0.0.1',
            '127.0.0.1',
            '2001:db8::1',  # IPv6
            '::1'  # IPv6 localhost
        ]

        for ip in valid_ips:
            search_log = SearchLog.objects.create(
                query=f'test {ip}',
                ip_address=ip,
                result_count=1,
                execution_time=0.1
            )
            self.assertEqual(search_log.ip_address, ip)

    def test_search_log_invalid_ip_address(self):
        """Test that invalid IP addresses raise validation error"""
        invalid_ips = [
            '999.999.999.999',
            'not-an-ip',
            '192.168.1',
            ''
        ]

        for ip in invalid_ips:
            with self.assertRaises(ValidationError):
                search_log = SearchLog(
                    query='test',
                    ip_address=ip,
                    result_count=1,
                    execution_time=0.1
                )
                search_log.full_clean()

    def test_search_log_result_count_validation(self):
        """Test result count validation (must be >= 0)"""
        # Valid result counts
        valid_counts = [0, 1, 100, 1000]
        for count in valid_counts:
            search_log = SearchLog.objects.create(
                query=f'test {count}',
                ip_address='127.0.0.1',
                result_count=count,
                execution_time=0.1
            )
            self.assertEqual(search_log.result_count, count)

    def test_search_log_negative_result_count(self):
        """Test that negative result count raises validation error"""
        with self.assertRaises(ValidationError):
            search_log = SearchLog(
                query='test',
                ip_address='127.0.0.1',
                result_count=-1,
                execution_time=0.1
            )
            search_log.full_clean()

    def test_search_log_filters_json_field(self):
        """Test JSON field functionality for filters"""
        filters_data = {
            'practice_area': 'criminal',
            'date_range': {'start': '2023-01-01', 'end': '2023-12-31'},
            'court': 'Supreme Court',
            'tags': ['important', 'precedent']
        }

        search_log = SearchLog.objects.create(
            query='complex search',
            ip_address='127.0.0.1',
            result_count=10,
            execution_time=0.5,
            filters=filters_data
        )

        self.assertEqual(search_log.filters, filters_data)
        self.assertEqual(search_log.filters['practice_area'], 'criminal')
        self.assertEqual(search_log.filters['tags'], ['important', 'precedent'])

    def test_search_log_filters_display_property(self):
        """Test the filters_display property"""
        # Test with filters
        search_log = SearchLog.objects.create(
            query='test',
            ip_address='127.0.0.1',
            result_count=5,
            execution_time=0.1,
            filters={'practice_area': 'civil', 'year': '2023'}
        )

        display = search_log.filters_display
        self.assertIn('practice_area: civil', display)
        self.assertIn('year: 2023', display)

    def test_search_log_filters_display_empty(self):
        """Test filters_display with empty or no filters"""
        # Test with empty dict
        search_log = SearchLog.objects.create(
            query='test',
            ip_address='127.0.0.1',
            result_count=5,
            execution_time=0.1,
            filters={}
        )
        self.assertEqual(search_log.filters_display, "No filters")

    def test_search_log_filters_display_false_values(self):
        """Test filters_display with falsy values"""
        search_log = SearchLog.objects.create(
            query='test',
            ip_address='127.0.0.1',
            result_count=5,
            execution_time=0.1,
            filters={'practice_area': '', 'year': None, 'active': False}
        )
        self.assertEqual(search_log.filters_display, "No filters")

    def test_search_log_user_foreign_key_set_null(self):
        """Test that user foreign key is set to null when user is deleted"""
        search_log = SearchLog.objects.create(**self.search_log_data)
        user_id = self.user.id

        # Delete the user
        self.user.delete()

        # Search log should still exist with user set to null
        search_log.refresh_from_db()
        self.assertIsNone(search_log.user)

    def test_search_log_click_tracking(self):
        """Test click tracking functionality"""
        search_log = SearchLog.objects.create(**self.search_log_data)

        # Initially no clicks
        self.assertFalse(search_log.clicked_result)
        self.assertIsNone(search_log.clicked_result_id)
        self.assertIsNone(search_log.clicked_result_position)

        # Update with click information
        search_log.clicked_result = True
        search_log.clicked_result_id = 123
        search_log.clicked_result_position = 3
        search_log.save()

        search_log.refresh_from_db()
        self.assertTrue(search_log.clicked_result)
        self.assertEqual(search_log.clicked_result_id, 123)
        self.assertEqual(search_log.clicked_result_position, 3)

    def test_search_log_query_max_length(self):
        """Test query field max length"""
        long_query = 'a' * 500  # Exactly max length
        search_log = SearchLog.objects.create(
            query=long_query,
            ip_address='127.0.0.1',
            result_count=1,
            execution_time=0.1
        )
        self.assertEqual(search_log.query, long_query)

    def test_search_log_ordering(self):
        """Test default ordering by timestamp descending"""
        # Create multiple search logs at different times
        with patch('django.utils.timezone.now') as mock_now:
            times = [
                timezone.make_aware(datetime(2023, 1, 1, 10, 0, 0)),
                timezone.make_aware(datetime(2023, 1, 1, 11, 0, 0)),
                timezone.make_aware(datetime(2023, 1, 1, 12, 0, 0))
            ]

            search_logs = []
            for i, time in enumerate(times):
                mock_now.return_value = time
                log = SearchLog.objects.create(
                    query=f'query {i}',
                    ip_address='127.0.0.1',
                    result_count=1,
                    execution_time=0.1
                )
                search_logs.append(log)

            # Check ordering (newest first)
            ordered_logs = list(SearchLog.objects.all())
            self.assertEqual(ordered_logs[0], search_logs[2])  # Latest first
            self.assertEqual(ordered_logs[1], search_logs[1])
            self.assertEqual(ordered_logs[2], search_logs[0])

    def test_search_log_db_indexes(self):
        """Test that database indexes are properly configured"""
        # This test verifies the model configuration
        # In a real scenario, you might check query performance
        search_log = SearchLog.objects.create(**self.search_log_data)

        # These queries should use indexes efficiently
        SearchLog.objects.filter(query='constitutional law')
        SearchLog.objects.filter(user=self.user)
        SearchLog.objects.filter(ip_address='192.168.1.1')
        SearchLog.objects.filter(session_id='session_12345')

        # Combined index queries
        SearchLog.objects.filter(query='constitutional law', timestamp__gte=timezone.now())
        SearchLog.objects.filter(user=self.user, timestamp__gte=timezone.now())


class PopularSearchModelTest(TestCase):
    def setUp(self):
        self.popular_search_data = {
            'query': 'contract law',
            'search_count': 10
        }

    def test_popular_search_creation(self):
        """Test creating a popular search entry"""
        popular_search = PopularSearch.objects.create(**self.popular_search_data)

        self.assertEqual(popular_search.query, 'contract law')
        self.assertEqual(popular_search.search_count, 10)
        self.assertIsNotNone(popular_search.last_searched)

    def test_popular_search_default_values(self):
        """Test default values for popular search"""
        popular_search = PopularSearch.objects.create(query='test query')

        self.assertEqual(popular_search.search_count, 0)
        self.assertIsNotNone(popular_search.last_searched)

    def test_popular_search_str_method(self):
        """Test string representation of PopularSearch"""
        popular_search = PopularSearch.objects.create(**self.popular_search_data)
        expected_str = "'contract law' (10 searches)"
        self.assertEqual(str(popular_search), expected_str)

    def test_popular_search_unique_query(self):
        """Test that query field is unique"""
        PopularSearch.objects.create(query='unique query', search_count=5)

        with self.assertRaises(IntegrityError):
            PopularSearch.objects.create(query='unique query', search_count=3)

    def test_popular_search_auto_update_timestamp(self):
        """Test that last_searched is automatically updated"""
        popular_search = PopularSearch.objects.create(query='test', search_count=1)
        original_timestamp = popular_search.last_searched

        # Update the search count
        popular_search.search_count = 2
        popular_search.save()

        popular_search.refresh_from_db()
        self.assertNotEqual(popular_search.last_searched, original_timestamp)
        self.assertGreater(popular_search.last_searched, original_timestamp)

    def test_popular_search_ordering(self):
        """Test default ordering by search count and last searched"""
        searches = [
            PopularSearch.objects.create(query='query1', search_count=5),
            PopularSearch.objects.create(query='query2', search_count=10),
            PopularSearch.objects.create(query='query3', search_count=10),
        ]

        # Update last_searched for query3 to be more recent
        searches[2].save()

        ordered_searches = list(PopularSearch.objects.all())

        # Should be ordered by search_count DESC, then last_searched DESC
        self.assertEqual(ordered_searches[0].search_count, 10)
        self.assertEqual(ordered_searches[1].search_count, 10)
        self.assertEqual(ordered_searches[2].search_count, 5)

    def test_popular_search_increment_count(self):
        """Test incrementing search count"""
        popular_search = PopularSearch.objects.create(query='increment test')

        # Increment count
        popular_search.search_count += 1
        popular_search.save()

        popular_search.refresh_from_db()
        self.assertEqual(popular_search.search_count, 1)

    def test_popular_search_get_or_create_pattern(self):
        """Test common get_or_create pattern for popular searches"""
        query = 'get or create test'

        # First call should create
        popular_search, created = PopularSearch.objects.get_or_create(
            query=query,
            defaults={'search_count': 1}
        )
        self.assertTrue(created)
        self.assertEqual(popular_search.search_count, 1)

        # Second call should get existing and increment
        popular_search, created = PopularSearch.objects.get_or_create(
            query=query,
            defaults={'search_count': 1}
        )
        self.assertFalse(created)
        popular_search.search_count += 1
        popular_search.save()

        self.assertEqual(popular_search.search_count, 2)


class SearchModelsIntegrationTest(TestCase):
    """Integration tests for both models working together"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='integrationuser',
            email='integration@example.com',
            password='testpass123'
        )

    def test_search_log_to_popular_search_workflow(self):
        """Test workflow from search log to popular search aggregation"""
        query = 'integration test query'

        # Create multiple search logs for the same query
        for i in range(3):
            SearchLog.objects.create(
                query=query,
                user=self.user if i % 2 == 0 else None,
                ip_address=f'192.168.1.{i+1}',
                result_count=i + 1,
                execution_time=0.1 * (i + 1)
            )

        # Simulate aggregation process
        search_logs = SearchLog.objects.filter(query=query)
        search_count = search_logs.count()

        popular_search, created = PopularSearch.objects.get_or_create(
            query=query,
            defaults={'search_count': search_count}
        )

        if not created:
            popular_search.search_count = search_count
            popular_search.save()

        self.assertEqual(popular_search.search_count, 3)
        self.assertEqual(search_logs.count(), 3)

    def test_search_analytics_queries(self):
        """Test common analytics queries across both models"""
        # Create test data
        queries = ['law', 'contract', 'criminal', 'law', 'contract', 'law']

        for query in queries:
            SearchLog.objects.create(
                query=query,
                ip_address='127.0.0.1',
                result_count=5,
                execution_time=0.1
            )

        # Test query frequency analysis
        from django.db.models import Count
        query_counts = SearchLog.objects.values('query').annotate(
            count=Count('query')
        ).order_by('-count')

        self.assertEqual(query_counts[0]['query'], 'law')
        self.assertEqual(query_counts[0]['count'], 3)

    def test_search_performance_tracking(self):
        """Test tracking search performance metrics"""
        # Create searches with different execution times
        execution_times = [0.1, 0.5, 1.0, 2.0, 0.3]

        for i, exec_time in enumerate(execution_times):
            SearchLog.objects.create(
                query=f'query {i}',
                ip_address='127.0.0.1',
                result_count=10,
                execution_time=exec_time
            )

        # Calculate average execution time
        from django.db.models import Avg
        avg_time = SearchLog.objects.aggregate(avg_time=Avg('execution_time'))

        expected_avg = sum(execution_times) / len(execution_times)
        self.assertAlmostEqual(avg_time['avg_time'], expected_avg, places=2)

    def test_user_search_history(self):
        """Test retrieving user search history"""
        # Create searches for user
        user_queries = ['history 1', 'history 2', 'history 3']

        for query in user_queries:
            SearchLog.objects.create(
                query=query,
                user=self.user,
                ip_address='127.0.0.1',
                result_count=1,
                execution_time=0.1
            )

        # Get user search history
        user_searches = SearchLog.objects.filter(user=self.user).order_by('-timestamp')

        self.assertEqual(user_searches.count(), 3)
        self.assertEqual(user_searches[0].query, 'history 3')  # Most recent first
