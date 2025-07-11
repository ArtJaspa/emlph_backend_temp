import json
import uuid
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile

from case.models import (
    Case, PracticeArea, RecentlyOpenedCase,
    CaseCitation, Keyword, CaseSummary
)
from task.models import Task
from highlight.models import Highlight

User = get_user_model()
from datetime import datetime, timedelta
import uuid

class CaseViewsTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client = APIClient()
        cls.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            first_name='user',
            last_name='userlast',
            password='testpass123'
        )
        cls.staff_user = User.objects.create_user(
            email='staff@example.com',
            username='staffuser',
            password='staffpass123',
            is_staff=True
        )

        cls.case1 = Case.objects.create(
            primary_title='Test Case 1',
            primary_case_number='GR-2024-001',
            decision_date=datetime.now().date(),
            fallo='Test fallo',
            status='live',
            views=10,
            ponente='Test Ponente',
            raw_xml='<case>Test XML</case>'
        )

        cls.case2 = Case.objects.create(
            primary_title='Test Case 2',
            primary_case_number='GR-2024-002',
            decision_date=datetime.now().date() - timedelta(days=30),
            status='raw',
            views=5
        )

        cls.practice_area1 = PracticeArea.objects.create(name='Criminal Law')
        cls.practice_area2 = PracticeArea.objects.create(name='Civil Law')

        cls.keyword1 = Keyword.objects.create(text='murder')
        cls.keyword2 = Keyword.objects.create(text='contract')

        cls.case_summary = CaseSummary.objects.create(
            case=cls.case1,
            summary_text='Test summary'
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)



class CaseViewTestCase(CaseViewsTestCase):
    def test_get_case_detail_by_id(self):
        """Test retrieving case details by ID"""
        url = reverse('case-detail', kwargs={'slug_or_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['primary_title'], 'Test Case 1')

        # Check views incremented for non-staff users
        self.case1.refresh_from_db()
        self.assertEqual(self.case1.views, 11)

    def test_get_case_detail_by_slug(self):
        """Test retrieving case details by slug"""
        self.case1.slug = 'test-case-1'
        self.case1.save()

        url = reverse('case-detail', kwargs={'slug_or_id': 'test-case-1'})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['primary_title'], 'Test Case 1')

    def test_get_case_detail_staff_no_view_increment(self):
        """Test that staff users don't increment view count"""
        self.client.force_authenticate(user=self.staff_user)
        url = reverse('case-detail', kwargs={'slug_or_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.case1.refresh_from_db()
        self.assertEqual(self.case1.views, 10)  # Should not increment

    def test_get_assigned_cases_staff(self):
        """Test staff user getting assigned cases"""
        task = Task.objects.create(
            title='Test Task',
            assigned_to=self.staff_user,
            case=self.case1
        )

        self.client.force_authenticate(user=self.staff_user)
        response = self.client.get('/api/cases/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_get_case_not_found(self):
        """Test 404 when case doesn't exist"""
        url = reverse('case-detail', kwargs={'slug_or_id': str(uuid.uuid4())})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CaseMetadataViewTestCase(CaseViewsTestCase):
    def test_get_case_metadata(self):
        """Test retrieving case metadata"""
        url = reverse('case-metadata', kwargs={'slug_or_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('primary_title', response.data)
        self.assertEqual(response.data['primary_title'], 'Test Case 1')


class CaseCitationsViewTestCase(CaseViewsTestCase):
    def test_get_case_citations(self):
        """Test retrieving case citations"""
        # Create citation
        CaseCitation.objects.create(
            citing_case=self.case1,
            cited_case=self.case2,
            treatment='cited'
        )

        url = reverse('case-citations', kwargs={'slug_or_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class CaseStatsViewTestCase(CaseViewsTestCase):
    def test_get_case_stats(self):
        """Test case statistics endpoint"""
        response = self.client.get('/api/cases/stats')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 2)
        self.assertEqual(response.data['live'], 1)
        self.assertEqual(response.data['raw'], 1)
        self.assertEqual(response.data['processing'], 0)


class CaseSummaryViewTestCase(CaseViewsTestCase):
    def test_get_case_summary(self):
        """Test retrieving case summary"""
        url = reverse('case-summary', kwargs={'case_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['summary_text'], 'Test summary')

    def test_get_case_summary_not_found(self):
        """Test 404 when case has no summary"""
        url = reverse('case-summary', kwargs={'case_id': str(self.case2.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_case_summary(self):
        """Test updating case summary"""
        url = f'/api/cases/summaries/{self.case_summary.id}'
        data = {'summary_text': 'Updated summary'}
        response = self.client.patch(url, data, format='json')

        # Note: There's a typo in the original code (HTTP_204_NO_CONTENTo)
        # This test assumes it should be HTTP_204_NO_CONTENT
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.case_summary.refresh_from_db()
        self.assertEqual(self.case_summary.summary_text, 'Updated summary')


class PracticeAreaViewTestCase(CaseViewsTestCase):
    def test_add_practice_areas(self):
        """Test adding practice areas to a case"""
        url = f'/api/cases/{self.case1.id}/add-practice-area'
        data = {'areas': ['Criminal Law', 'Constitutional Law']}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.case1.practice_areas.count(), 2)

    def test_add_practice_areas_invalid_format(self):
        """Test adding practice areas with invalid format"""
        url = f'/api/cases/{self.case1.id}/add-practice-area'
        data = {'areas': 'not a list'}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_remove_practice_area(self):
        """Test removing practice area from a case"""
        self.case1.practice_areas.add(self.practice_area1)

        url = f'/api/cases/{self.case1.id}/remove-practice-area'
        data = {'area': 'Criminal Law'}
        response = self.client.delete(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.case1.practice_areas.count(), 0)

    def test_remove_nonexistent_practice_area(self):
        """Test removing non-existent practice area"""
        url = f'/api/cases/{self.case1.id}/remove-practice-area'
        data = {'area': 'Nonexistent Law'}
        response = self.client.delete(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class BookmarkCaseViewTestCase(CaseViewsTestCase):
    def test_bookmark_case(self):
        """Test bookmarking a case"""
        self.client.force_authenticate(user=self.user)
        url = f'/api/cases/{self.case1.id}/bookmark'
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(self.case1.bookmarked_by.filter(id=self.user.id).exists())

    def test_unbookmark_case(self):
        """Test unbookmarking a case"""
        self.case1.bookmarked_by.add(self.user)
        self.client.force_authenticate(user=self.user)

        url = f'/api/cases/{self.case1.id}/bookmark'
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(self.case1.bookmarked_by.filter(id=self.user.id).exists())

    def test_get_bookmarked_cases(self):
        """Test retrieving bookmarked cases"""
        self.case1.bookmarked_by.add(self.user)
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/api/cases/bookmarked')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class MostSearchedCaseViewTestCase(CaseViewsTestCase):
    def test_get_most_searched_cases(self):
        """Test retrieving most searched cases"""
        response = self.client.get('/api/cases/most-searched')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(response.data), 5)  # Max 5 cases
        # Should be ordered by views (descending)
        if len(response.data) > 1:
            self.assertGreaterEqual(response.data[0]['views'], response.data[1]['views'])


class RecentlyOpenedCasesViewTestCase(CaseViewsTestCase):
    def test_get_recently_opened_cases(self):
        """Test retrieving recently opened cases"""
        RecentlyOpenedCase.objects.create(
            user=self.user,
            case=self.case1,
            last_viewed=datetime.now()
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/cases/history')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class MyAnnotationsViewTestCase(CaseViewsTestCase):
    def test_get_my_annotations(self):
        """Test retrieving user's annotations"""
        Highlight.objects.create(
            user=self.user,
            case=self.case1,
            text='Test highlight',
            start_offset=0,
            end_offset=10
        )

        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/cases/annotations')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class KeywordsViewTestCase(CaseViewsTestCase):
    def test_get_all_keywords(self):
        """Test retrieving all keywords"""
        response = self.client.get('/api/cases/keywords')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('murder', response.data)
        self.assertIn('contract', response.data)

    def test_search_keywords(self):
        """Test searching keywords"""
        response = self.client.get('/api/cases/keywords?q=mur')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('murder', response.data)
        self.assertNotIn('contract', response.data)


class CitationAnalysisViewTestCase(CaseViewsTestCase):
    def setUp(self):
        super().setUp()
        # Create citations for analysis
        CaseCitation.objects.create(
            citing_case=self.case2,
            cited_case=self.case1,
            treatment='cited',
            created_at=datetime.now() - timedelta(days=365)
        )
        CaseCitation.objects.create(
            citing_case=self.case2,
            cited_case=self.case1,
            treatment='overruled',
            created_at=datetime.now() - timedelta(days=30)
        )

    def test_get_citation_analysis(self):
        """Test citation analysis endpoint"""
        url = reverse('case-citation-analysis', kwargs={'case_id': str(self.case1.id)})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('citations_received', response.data)
        self.assertIn('citations_made', response.data)
        self.assertIn('key_metrics', response.data)
        self.assertEqual(response.data['citations_received']['total_count'], 2)


class PrecedingCasesViewTestCase(CaseViewsTestCase):
    def test_get_preceding_cases_by_id(self):
        """Test retrieving preceding cases by case ID"""
        # Create a case with same case number
        Case.objects.create(
            primary_title='Preceding Case',
            primary_case_number='GR-2024-001',
            decision_date=datetime.now().date() - timedelta(days=60),
            status='live'
        )

        url = f'/api/cases/{self.case1.id}/preceding_cases'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class FunctionBasedViewTestCase(CaseViewsTestCase):
    def test_get_total_cases(self):
        """Test total cases endpoint"""
        response = self.client.get('/api/cases/total')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 2)

    def test_get_ponentes(self):
        """Test ponentes endpoint"""
        response = self.client.get('/api/cases/ponentes')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('Test Ponente', response.data)

    @patch('case.views.CaseXMLHandler')
    def test_add_new_ref_citation(self, mock_xml_handler):
        """Test adding new reference citation"""
        mock_handler = MagicMock()
        mock_xml_handler.return_value = mock_handler
        mock_handler.get_updated_xml.return_value = '<updated>XML</updated>'

        url = f'/api/cases/{self.case1.id}/add-new-citation'
        data = {'target_text': 'sample citation text'}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        mock_handler.create_new_ref.assert_called_once_with('sample citation text')

    def test_add_new_ref_citation_missing_text(self):
        """Test adding citation without target text"""
        url = f'/api/cases/{self.case1.id}/add-new-citation'
        data = {}
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_fallo(self):
        """Test updating case fallo"""
        url = f'/api/cases/{self.case1.id}/update-fallo'
        data = {'fallo': 'Updated fallo'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.case1.refresh_from_db()
        self.assertEqual(self.case1.fallo, 'Updated fallo')

    def test_update_opinion(self):
        """Test updating case opinion"""
        url = f'/api/cases/{self.case1.id}/update-opinion'
        data = {'opinion': 'Updated opinion'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.case1.refresh_from_db()
        self.assertEqual(self.case1.opinion, 'Updated opinion')

    def test_update_motion(self):
        """Test updating case motion"""
        url = f'/api/cases/{self.case1.id}/update-pending-incident'
        data = {'pendingIncident': 'Updated motion'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.case1.refresh_from_db()
        self.assertEqual(self.case1.motion, 'Updated motion')

    @patch('case.views.CaseXMLHandler')
    def test_delete_citation(self, mock_xml_handler):
        """Test deleting citation"""
        mock_handler = MagicMock()
        mock_xml_handler.return_value = mock_handler
        mock_handler.get_updated_xml.return_value = '<updated>XML</updated>'

        url = f'/api/cases/{self.case1.id}/delete-citation'
        data = {'target_text': 'citation to delete'}
        response = self.client.delete(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        mock_handler.remove_ref_tags.assert_called_once_with('citation to delete')

    @patch('case.views.CaseXMLHandler')
    def test_update_citation_ref_with_case(self, mock_xml_handler):
        """Test updating citation reference with target case"""
        mock_handler = MagicMock()
        mock_xml_handler.return_value = mock_handler
        mock_handler.update_ref.return_value = True
        mock_handler.get_updated_xml.return_value = '<updated>XML</updated>'

        url = f'/api/cases/{self.case1.id}/add-document-id'
        data = {
            'target_text': 'citation text',
            'case_id': str(self.case2.id),
            'treatment': 'cited',
            'type': 'precedent'
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

    @patch('case.views.CaseXMLHandler')
    def test_update_citation_ref_unlink(self, mock_xml_handler):
        """Test unlinking citation reference"""
        mock_handler = MagicMock()
        mock_xml_handler.return_value = mock_handler
        mock_handler.get_updated_xml.return_value = '<updated>XML</updated>'

        url = f'/api/cases/{self.case1.id}/add-document-id'
        data = {'target_text': 'citation text'}  # No case_id to unlink
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_handler.unlink_ref.assert_called_once_with('citation text')


class ErrorHandlingTestCase(CaseViewsTestCase):
    def test_invalid_uuid_fallback_to_slug(self):
        """Test that invalid UUID falls back to slug lookup"""
        self.case1.slug = 'invalid-uuid-string'
        self.case1.save()

        url = reverse('case-detail', kwargs={'slug_or_id': 'invalid-uuid-string'})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_nonexistent_case_by_slug(self):
        """Test 404 for non-existent case by slug"""
        url = reverse('case-detail', kwargs={'slug_or_id': 'nonexistent-slug'})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_nonexistent_case(self):
        """Test updating non-existent case"""
        fake_id = str(uuid.uuid4())
        url = f'/api/cases/{fake_id}/update-fallo'
        data = {'fallo': 'Updated fallo'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
