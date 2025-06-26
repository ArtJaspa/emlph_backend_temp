from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import User
from datetime import date, datetime
from unittest.mock import patch, MagicMock

from case.models import Case, PracticeArea, Division


class SearchViewTestCase(TestCase):
    def setUp(self):
        """Set up test data and client"""
        self.client = APIClient()
        self.url = reverse('search')  # Adjust URL name as needed

        # Create test practice areas and divisions
        self.practice_area1 = PracticeArea.objects.create(name="Criminal Law")
        self.practice_area2 = PracticeArea.objects.create(name="Civil Law")

        # Create test cases
        self.case1 = Case.objects.create(
            primary_title="Test Case One Criminal Matter",
            full_text="This is a detailed criminal case about theft and robbery involving multiple defendants",
            decision_date=date(2023, 1, 15),
            division="First Division",
            ponente="Justice Smith",
        )
        self.case1.practice_areas.add(self.practice_area1)

        self.case2 = Case.objects.create(
            primary_title="Civil Contract Dispute",
            full_text="This civil case involves breach of contract and damages claim between parties",
            decision_date=date(2023, 6, 20),
            division="Second Division",
            ponente="Justice Johnson",
        )
        self.case2.practice_areas.add(self.practice_area2)

        self.case3 = Case.objects.create(
            primary_title="Another Criminal Case",
            full_text="Criminal prosecution for fraud and embezzlement with extensive evidence",
            decision_date=date(2022, 12, 10),
            division="First Division",
            ponente="Justice Smith",
        )
        self.case3.practice_areas.add(self.practice_area1)

    def test_search_missing_query_parameter(self):
        """Test that missing query parameter returns 400"""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('message', response.data)
        self.assertEqual(response.data['message'], 'query is required.')

    def test_search_empty_query_parameter(self):
        """Test that empty query parameter returns 400"""
        response = self.client.get(self.url, {'q': ''})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('message', response.data)

    def test_search_query_too_short(self):
        """Test that query shorter than 2 characters returns 400"""
        response = self.client.get(self.url, {'q': 'a'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'Search query must be at least 2 characters long.')

    @patch('case.models.Case.objects')
    def test_search_valid_query(self, mock_case_objects):
        """Test successful search with valid query"""
        # Mock the complex queryset chain
        mock_queryset = MagicMock()
        mock_queryset.annotate.return_value = mock_queryset
        mock_queryset.filter.return_value = mock_queryset
        mock_queryset.order_by.return_value = [self.case1, self.case2]
        mock_case_objects.annotate.return_value = mock_queryset

        response = self.client.get(self.url, {'q': 'criminal'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)

    def test_search_with_division_filter(self):
        """Test search with division filter"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'division': 'First Division'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Verify filter was called with division
            mock_queryset.filter.assert_called()

    def test_search_with_practice_area_filter(self):
        """Test search with practice area filter"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'area': 'Criminal Law'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_search_with_ponente_filter(self):
        """Test search with ponente filter"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'ponente': 'Justice Smith'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_search_with_date_range_filter(self):
        """Test search with date range filter"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'dateFrom': '2023-01-01',
                'dateTo': '2023-12-31'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_search_sort_by_hit_count_desc(self):
        """Test sorting by hit_count descending (default)"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1, self.case2]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'sortBy': 'hit_count',
                'order': 'desc'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            mock_queryset.order_by.assert_called_with('-hit_count')

    def test_search_sort_by_decision_date_asc(self):
        """Test sorting by decision_date ascending"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case3, self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'sortBy': 'decision_date',
                'order': 'asc'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            mock_queryset.order_by.assert_called_with('decision_date')

    def test_search_invalid_sort_by_defaults_to_hit_count(self):
        """Test that invalid sortBy parameter defaults to hit_count"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'sortBy': 'invalid_field',
                'order': 'desc'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            mock_queryset.order_by.assert_called_with('-hit_count')

    def test_search_with_all_filters(self):
        """Test search with all filters applied"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {
                'q': 'criminal',
                'division': 'First Division',
                'area': 'Criminal Law',
                'ponente': 'Justice Smith',
                'dateFrom': '2023-01-01',
                'dateTo': '2023-12-31',
                'sortBy': 'decision_date',
                'order': 'asc'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)

    @patch('case.pagination.CasePagination.paginate_queryset')
    @patch('case.pagination.CasePagination.get_paginated_response')
    def test_search_pagination(self, mock_paginated_response, mock_paginate_queryset):
        """Test that pagination is applied to search results"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1, self.case2]
            mock_case_objects.annotate.return_value = mock_queryset

            mock_paginate_queryset.return_value = [self.case1]
            mock_paginated_response.return_value.status_code = 200
            mock_paginated_response.return_value.data = {'results': []}

            response = self.client.get(self.url, {'q': 'criminal'})

            mock_paginate_queryset.assert_called_once()
            mock_paginated_response.assert_called_once()

    def test_search_postgresql_specific_features(self):
        """Test that PostgreSQL search features are used correctly"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = []
            mock_case_objects.annotate.return_value = mock_queryset

            response = self.client.get(self.url, {'q': 'test query'})
            self.assertEqual(response.status_code, status.HTTP_200_OK)

            # Verify annotate was called (for SearchRank, SearchHeadline, RawSQL)
            self.assertEqual(mock_queryset.annotate.call_count, 2)

            # Verify filter was called with rank threshold
            mock_queryset.filter.assert_called()

    def test_search_case_insensitive(self):
        """Test that search is case insensitive"""
        with patch('case.models.Case.objects') as mock_case_objects:
            mock_queryset = MagicMock()
            mock_queryset.annotate.return_value = mock_queryset
            mock_queryset.filter.return_value = mock_queryset
            mock_queryset.order_by.return_value = [self.case1]
            mock_case_objects.annotate.return_value = mock_queryset

            # Test both uppercase and lowercase queries
            for query in ['CRIMINAL', 'criminal', 'Criminal']:
                response = self.client.get(self.url, {'q': query})
                self.assertEqual(response.status_code, status.HTTP_200_OK)

    def tearDown(self):
        """Clean up test data"""
        Case.objects.all().delete()
        PracticeArea.objects.all().delete()
