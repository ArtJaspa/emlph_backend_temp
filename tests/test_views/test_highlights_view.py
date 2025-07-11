
import json
import uuid
from datetime import datetime

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from highlight.models import Highlight
from case.models import Case

User = get_user_model()


class HighlightViewsTestCase(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Create test users
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )

        # Create test case
        self.case1 = Case.objects.create(
            primary_title='Test Case 1',
            primary_case_number='GR-2024-001',
            decision_date=datetime.now().date(),
            status='live'
        )

        self.case2 = Case.objects.create(
            primary_title='Test Case 2',
            primary_case_number='GR-2024-002',
            decision_date=datetime.now().date(),
            status='live'
        )

        # Create test highlights
        self.highlight1 = Highlight.objects.create(
            user=self.user1,
            case=self.case1,
            text='First highlight text',
            start_offset=0,
            end_offset=20,
            note='First note'
        )

        self.highlight2 = Highlight.objects.create(
            user=self.user1,
            case=self.case1,
            text='Second highlight text',
            start_offset=25,
            end_offset=45,
            note='Second note'
        )

        # Highlight by different user (should not appear in user1's results)
        self.highlight3 = Highlight.objects.create(
            user=self.user2,
            case=self.case1,
            text='User2 highlight',
            start_offset=50,
            end_offset=70,
            note='User2 note'
        )


class HighlightsViewGetTestCase(HighlightViewsTestCase):
    def test_get_highlights_authenticated_user(self):
        """Test retrieving highlights for authenticated user"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case1.id}'  # Assuming this is how the URL is structured
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)  # Only user1's highlights

        # Check that highlights are ordered by id
        self.assertEqual(response.data[0]['text'], 'First highlight text')
        self.assertEqual(response.data[1]['text'], 'Second highlight text')

    def test_get_highlights_different_user(self):
        """Test that users only see their own highlights"""
        self.client.force_authenticate(user=self.user2)
        url = f'/api/highlights/{self.case1.id}'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)  # Only user2's highlight
        self.assertEqual(response.data[0]['text'], 'User2 highlight')

    def test_get_highlights_no_highlights(self):
        """Test retrieving highlights when none exist for user and case"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case2.id}'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_get_highlights_unauthenticated(self):
        """Test that unauthenticated users cannot access highlights"""
        url = f'/api/highlights/{self.case1.id}'
        response = self.client.get(url)

        # This will depend on your authentication setup
        # Adjust the expected status code based on your DRF authentication configuration
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])

    def test_get_highlights_nonexistent_case(self):
        """Test 404 when case doesn't exist"""
        self.client.force_authenticate(user=self.user1)
        fake_case_id = str(uuid.uuid4())
        url = f'/api/highlights/{fake_case_id}'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class HighlightsViewPostTestCase(HighlightViewsTestCase):
    def test_create_highlight_success(self):
        """Test creating a new highlight successfully"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case2.id}'
        data = {
            'text': 'New highlight text',
            'start_offset': 100,
            'end_offset': 120,
            'note': 'New highlight note'
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('text', response.data)
        self.assertEqual(response.data['text'], 'New highlight text')

        # Verify highlight was created in database
        new_highlight = Highlight.objects.filter(
            user=self.user1,
            case=self.case2,
            text='New highlight text'
        ).first()
        self.assertIsNotNone(new_highlight)
        self.assertEqual(new_highlight.start_offset, 100)
        self.assertEqual(new_highlight.end_offset, 120)

    def test_create_highlight_invalid_data(self):
        """Test creating highlight with invalid data"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case1.id}'
        data = {
            'text': '',  # Invalid: empty text
            'start_offset': 'invalid',  # Invalid: non-integer
            'end_offset': 120
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data.keys() if isinstance(response.data, dict) else [])

    def test_create_highlight_missing_required_fields(self):
        """Test creating highlight with missing required fields"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case1.id}'
        data = {
            'note': 'Just a note, no required fields'
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_highlight_nonexistent_case(self):
        """Test creating highlight for non-existent case"""
        self.client.force_authenticate(user=self.user1)
        fake_case_id = str(uuid.uuid4())
        url = f'/api/highlights/{fake_case_id}'
        data = {
            'text': 'New highlight text',
            'start_offset': 100,
            'end_offset': 120
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_highlight_unauthenticated(self):
        """Test that unauthenticated users cannot create highlights"""
        url = f'/api/highlights/{self.case1.id}'
        data = {
            'text': 'New highlight text',
            'start_offset': 100,
            'end_offset': 120
        }
        response = self.client.post(url, data, format='json')

        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])


class HighlightsViewPatchTestCase(HighlightViewsTestCase):
    def test_update_highlight_note_success(self):
        """Test updating highlight note successfully"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight1.id}'
        data = {'note': 'Updated note text'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Verify note was updated
        self.highlight1.refresh_from_db()
        self.assertEqual(self.highlight1.note, 'Updated note text')

    def test_update_highlight_note_empty_note(self):
        """Test updating highlight with empty note"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight1.id}'
        data = {'note': ''}
        response = self.client.patch(url, data, format='json')

        # Note: There's a syntax error in your original code: {'error', 'Note is required'}
        # should be {'error': 'Note is required'}. This test assumes the corrected version
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_update_highlight_note_missing_note_field(self):
        """Test updating highlight without note field"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight1.id}'
        data = {'other_field': 'some value'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_nonexistent_highlight(self):
        """Test updating non-existent highlight"""
        self.client.force_authenticate(user=self.user1)
        fake_highlight_id = 99999
        url = f'/api/highlights/{fake_highlight_id}'
        data = {'note': 'Updated note'}
        response = self.client.patch(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_other_users_highlight(self):
        """Test that users cannot update other users' highlights"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight3.id}'  # highlight3 belongs to user2
        data = {'note': 'Trying to update other users highlight'}
        response = self.client.patch(url, data, format='json')

        # This should either return 404 (if you filter by user) or 403 (if you check ownership)
        # Adjust based on your actual implementation
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])


class HighlightsViewDeleteTestCase(HighlightViewsTestCase):
    def test_delete_highlight_success(self):
        """Test deleting highlight successfully"""
        self.client.force_authenticate(user=self.user1)
        highlight_id = self.highlight1.id
        url = f'/api/highlights/{highlight_id}'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Verify highlight was deleted
        self.assertFalse(Highlight.objects.filter(id=highlight_id).exists())

    def test_delete_nonexistent_highlight(self):
        """Test deleting non-existent highlight"""
        self.client.force_authenticate(user=self.user1)
        fake_highlight_id = 99999
        url = f'/api/highlights/{fake_highlight_id}'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_other_users_highlight(self):
        """Test that users cannot delete other users' highlights"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight3.id}'  # highlight3 belongs to user2
        response = self.client.delete(url)

        # Should return 404 or 403 depending on implementation
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])


class DeleteNoteViewTestCase(HighlightViewsTestCase):
    def test_delete_note_success(self):
        """Test deleting note from highlight successfully"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight1.id}/delete_note'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Verify note was deleted (set to None)
        self.highlight1.refresh_from_db()
        self.assertIsNone(self.highlight1.note)

    def test_delete_note_highlight_without_note(self):
        """Test deleting note from highlight that has no note"""
        # Create highlight without note
        highlight_no_note = Highlight.objects.create(
            user=self.user1,
            case=self.case1,
            text='Highlight without note',
            start_offset=200,
            end_offset=220
        )

        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{highlight_no_note.id}/delete_note'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Should still work, note should remain None
        highlight_no_note.refresh_from_db()
        self.assertIsNone(highlight_no_note.note)

    def test_delete_note_nonexistent_highlight(self):
        """Test deleting note from non-existent highlight"""
        self.client.force_authenticate(user=self.user1)
        fake_highlight_id = 99999
        url = f'/api/highlights/{fake_highlight_id}/delete_note'
        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_note_other_users_highlight(self):
        """Test that users cannot delete notes from other users' highlights"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.highlight3.id}/delete_note'  # highlight3 belongs to user2
        response = self.client.delete(url)

        # Should return 404 or 403 depending on implementation
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

    def test_delete_note_unauthenticated(self):
        """Test that unauthenticated users cannot delete notes"""
        url = f'/api/highlights/{self.highlight1.id}/delete_note'
        response = self.client.delete(url)

        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])


class HighlightPermissionsTestCase(HighlightViewsTestCase):
    """Test various permission scenarios"""

    def test_user_isolation(self):
        """Test that users can only access their own highlights"""
        # User1 should see only their highlights
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case1.id}'
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        # User2 should see only their highlights
        self.client.force_authenticate(user=self.user2)
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_cross_user_operations(self):
        """Test that users cannot perform operations on other users' highlights"""
        self.client.force_authenticate(user=self.user1)

        # Try to update user2's highlight
        url = f'/api/highlights/{self.highlight3.id}'
        data = {'note': 'Attempting to update'}
        response = self.client.patch(url, data, format='json')
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

        # Try to delete user2's highlight
        response = self.client.delete(url)
        self.assertIn(response.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])


class HighlightEdgeCasesTestCase(HighlightViewsTestCase):
    """Test edge cases and error conditions"""

    def test_invalid_http_methods(self):
        """Test invalid HTTP methods on endpoints"""
        self.client.force_authenticate(user=self.user1)

        # Test PUT on highlights endpoint (should not be allowed)
        url = f'/api/highlights/{self.case1.id}'
        response = self.client.put(url, {})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        # Test POST on delete_note endpoint (should not be allowed)
        url = f'/api/highlights/{self.highlight1.id}/delete_note'
        response = self.client.post(url, {})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_malformed_data(self):
        """Test handling of malformed request data"""
        self.client.force_authenticate(user=self.user1)
        url = f'/api/highlights/{self.case1.id}'

        # Send invalid JSON
        response = self.client.post(
            url,
            'invalid json string',
            content_type='application/json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
