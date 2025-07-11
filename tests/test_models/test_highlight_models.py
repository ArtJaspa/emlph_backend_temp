from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from datetime import date, datetime
from unittest.mock import patch

from .models import Highlight
from case.models import Case
from accounts.models import User


class HighlightModelTest(TestCase):
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        # Create test case
        self.case = Case.objects.create(
            id='test-case-highlight',
            primary_title='Test Case for Highlights',
            primary_case_number='GR-HIGHLIGHT-001',
            decision_date=date(2023, 1, 15),
            full_text='This is a sample case text that can be highlighted by users for reference and study purposes.',
            ponente='Justice Highlight',
            division='First Division'
        )

        self.highlight_data = {
            'highlighted_text': 'sample case text',
            'start_offset': 10,
            'length': 16,
            'note': 'This is an important legal principle',
            'color': '#FFFF00',
            'case': self.case,
            'user': self.user
        }

    def test_highlight_creation_with_all_fields(self):
        """Test creating a highlight with all fields populated"""
        highlight = Highlight.objects.create(**self.highlight_data)

        self.assertEqual(highlight.highlighted_text, 'sample case text')
        self.assertEqual(highlight.start_offset, 10)
        self.assertEqual(highlight.length, 16)
        self.assertEqual(highlight.note, 'This is an important legal principle')
        self.assertEqual(highlight.color, '#FFFF00')
        self.assertEqual(highlight.case, self.case)
        self.assertEqual(highlight.user, self.user)
        self.assertIsNotNone(highlight.created_at)
        self.assertIsNotNone(highlight.updated_at)

    def test_highlight_creation_with_minimal_fields(self):
        """Test creating a highlight with only required fields"""
        minimal_data = {
            'case': self.case,
            'user': self.user
        }
        highlight = Highlight.objects.create(**minimal_data)

        self.assertEqual(highlight.case, self.case)
        self.assertEqual(highlight.user, self.user)
        self.assertIsNone(highlight.highlighted_text)
        self.assertIsNone(highlight.start_offset)
        self.assertIsNone(highlight.length)
        self.assertIsNone(highlight.note)
        self.assertIsNone(highlight.color)

    def test_highlight_auto_timestamps(self):
        """Test that created_at and updated_at are automatically set"""
        with patch('django.utils.timezone.now') as mock_now:
            mock_time = datetime(2023, 1, 1, 12, 0, 0)
            mock_now.return_value = mock_time

            highlight = Highlight.objects.create(
                case=self.case,
                user=self.user,
                highlighted_text='test text'
            )

            self.assertEqual(highlight.created_at, mock_time)
            self.assertEqual(highlight.updated_at, mock_time)

    def test_highlight_updated_at_changes_on_save(self):
        """Test that updated_at changes when the highlight is modified"""
        highlight = Highlight.objects.create(**self.highlight_data)
        original_updated_at = highlight.updated_at

        # Wait a moment and update the highlight
        highlight.note = 'Updated note'
        highlight.save()

        highlight.refresh_from_db()
        self.assertNotEqual(highlight.updated_at, original_updated_at)
        self.assertGreater(highlight.updated_at, original_updated_at)

    def test_highlight_case_relationship(self):
        """Test the foreign key relationship with Case"""
        highlight = Highlight.objects.create(**self.highlight_data)

        # Test forward relationship
        self.assertEqual(highlight.case, self.case)

        # Test reverse relationship (case can have multiple highlights)
        highlights_for_case = self.case.highlight_set.all()
        self.assertIn(highlight, highlights_for_case)

    def test_highlight_user_relationship(self):
        """Test the foreign key relationship with User"""
        highlight = Highlight.objects.create(**self.highlight_data)

        # Test forward relationship
        self.assertEqual(highlight.user, self.user)

        # Test reverse relationship (user can have multiple highlights)
        user_highlights = self.user.highlight_set.all()
        self.assertIn(highlight, user_highlights)

    def test_highlight_cascade_delete_case(self):
        """Test that highlights are deleted when the associated case is deleted"""
        highlight = Highlight.objects.create(**self.highlight_data)
        highlight_id = highlight.id

        # Delete the case
        self.case.delete()

        # Highlight should be deleted due to CASCADE
        with self.assertRaises(Highlight.DoesNotExist):
            Highlight.objects.get(id=highlight_id)

    def test_highlight_cascade_delete_user(self):
        """Test that highlights are deleted when the associated user is deleted"""
        highlight = Highlight.objects.create(**self.highlight_data)
        highlight_id = highlight.id

        # Delete the user
        self.user.delete()

        # Highlight should be deleted due to CASCADE
        with self.assertRaises(Highlight.DoesNotExist):
            Highlight.objects.get(id=highlight_id)

    def test_multiple_highlights_per_case(self):
        """Test that a case can have multiple highlights"""
        highlight1 = Highlight.objects.create(
            highlighted_text='first highlight',
            start_offset=0,
            length=10,
            case=self.case,
            user=self.user
        )

        highlight2 = Highlight.objects.create(
            highlighted_text='second highlight',
            start_offset=20,
            length=15,
            case=self.case,
            user=self.user
        )

        case_highlights = self.case.highlight_set.all()
        self.assertEqual(case_highlights.count(), 2)
        self.assertIn(highlight1, case_highlights)
        self.assertIn(highlight2, case_highlights)

    def test_multiple_highlights_per_user(self):
        """Test that a user can have multiple highlights"""
        # Create another case for the second highlight
        case2 = Case.objects.create(
            id='test-case-highlight-2',
            primary_title='Second Test Case',
            primary_case_number='GR-HIGHLIGHT-002',
            decision_date=date(2023, 2, 15),
            full_text='Another case text for highlighting.'
        )

        highlight1 = Highlight.objects.create(
            highlighted_text='highlight in first case',
            case=self.case,
            user=self.user
        )

        highlight2 = Highlight.objects.create(
            highlighted_text='highlight in second case',
            case=case2,
            user=self.user
        )

        user_highlights = self.user.highlight_set.all()
        self.assertEqual(user_highlights.count(), 2)
        self.assertIn(highlight1, user_highlights)
        self.assertIn(highlight2, user_highlights)

    def test_highlight_text_offset_and_length(self):
        """Test highlight text positioning fields"""
        highlight = Highlight.objects.create(
            highlighted_text='case text',
            start_offset=15,
            length=9,
            case=self.case,
            user=self.user
        )

        self.assertEqual(highlight.start_offset, 15)
        self.assertEqual(highlight.length, 9)

        # Verify the highlighted text matches the expected substring
        full_text = self.case.full_text
        expected_text = full_text[15:15+9]
        self.assertEqual(highlight.highlighted_text, expected_text)

    def test_highlight_color_field(self):
        """Test the color field accepts various color formats"""
        color_formats = [
            '#FFFF00',      # Hex color
            'yellow',       # Named color
            'rgb(255,255,0)', # RGB format
            '#FF0',         # Short hex
        ]

        for i, color in enumerate(color_formats):
            highlight = Highlight.objects.create(
                highlighted_text=f'text {i}',
                color=color,
                case=self.case,
                user=self.user
            )
            self.assertEqual(highlight.color, color)

    def test_highlight_long_note(self):
        """Test that the note field can handle large text"""
        long_note = "This is a very long note. " * 100  # Create a long string

        highlight = Highlight.objects.create(
            highlighted_text='important text',
            note=long_note,
            case=self.case,
            user=self.user
        )

        self.assertEqual(highlight.note, long_note)

    def test_highlight_negative_offset_and_length(self):
        """Test behavior with negative offset and length values"""
        highlight = Highlight.objects.create(
            highlighted_text='test text',
            start_offset=-1,
            length=-5,
            case=self.case,
            user=self.user
        )

        # Should accept negative values (business logic should handle validation)
        self.assertEqual(highlight.start_offset, -1)
        self.assertEqual(highlight.length, -5)

    def test_highlight_zero_values(self):
        """Test behavior with zero offset and length values"""
        highlight = Highlight.objects.create(
            highlighted_text='',
            start_offset=0,
            length=0,
            case=self.case,
            user=self.user
        )

        self.assertEqual(highlight.start_offset, 0)
        self.assertEqual(highlight.length, 0)
        self.assertEqual(highlight.highlighted_text, '')

    def test_highlight_ordering_by_creation_date(self):
        """Test ordering highlights by creation date"""
        with patch('django.utils.timezone.now') as mock_now:
            # Create first highlight
            mock_now.return_value = datetime(2023, 1, 1, 12, 0, 0)
            highlight1 = Highlight.objects.create(
                highlighted_text='first',
                case=self.case,
                user=self.user
            )

            # Create second highlight later
            mock_now.return_value = datetime(2023, 1, 1, 13, 0, 0)
            highlight2 = Highlight.objects.create(
                highlighted_text='second',
                case=self.case,
                user=self.user
            )

            # Order by creation date
            highlights = Highlight.objects.filter(case=self.case).order_by('created_at')
            self.assertEqual(list(highlights), [highlight1, highlight2])

            # Reverse order
            highlights_desc = Highlight.objects.filter(case=self.case).order_by('-created_at')
            self.assertEqual(list(highlights_desc), [highlight2, highlight1])

    def test_highlight_queryset_filtering(self):
        """Test filtering highlights by various criteria"""
        # Create highlights with different colors
        yellow_highlight = Highlight.objects.create(
            color='yellow',
            case=self.case,
            user=self.user
        )

        blue_highlight = Highlight.objects.create(
            color='blue',
            case=self.case,
            user=self.user
        )

        # Filter by color
        yellow_highlights = Highlight.objects.filter(color='yellow')
        self.assertIn(yellow_highlight, yellow_highlights)
        self.assertNotIn(blue_highlight, yellow_highlights)

        # Filter by user
        user_highlights = Highlight.objects.filter(user=self.user)
        self.assertEqual(user_highlights.count(), 2)

        # Filter by case
        case_highlights = Highlight.objects.filter(case=self.case)
        self.assertEqual(case_highlights.count(), 2)

    def test_highlight_string_representation(self):
        """Test string representation if __str__ method is added later"""
        highlight = Highlight.objects.create(**self.highlight_data)

        # Default string representation includes class name and pk
        str_repr = str(highlight)
        self.assertIn('Highlight', str_repr)
        self.assertIn(str(highlight.pk), str_repr)


class HighlightModelEdgeCaseTest(TestCase):
    """Additional edge case tests for the Highlight model"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='edgeuser',
            email='edge@example.com',
            password='testpass123'
        )

        self.case = Case.objects.create(
            id='edge-case',
            primary_title='Edge Case',
            primary_case_number='GR-EDGE-001',
            decision_date=date(2023, 1, 1),
            full_text='Edge case text'
        )

    def test_highlight_with_empty_strings(self):
        """Test creating highlight with empty string values"""
        highlight = Highlight.objects.create(
            highlighted_text='',
            note='',
            color='',
            case=self.case,
            user=self.user
        )

        self.assertEqual(highlight.highlighted_text, '')
        self.assertEqual(highlight.note, '')
        self.assertEqual(highlight.color, '')

    def test_highlight_with_very_large_offset(self):
        """Test highlight with offset larger than text length"""
        large_offset = 999999
        highlight = Highlight.objects.create(
            start_offset=large_offset,
            length=10,
            case=self.case,
            user=self.user
        )

        self.assertEqual(highlight.start_offset, large_offset)

    def test_highlight_bulk_operations(self):
        """Test bulk creation and deletion of highlights"""
        highlights_data = [
            {
                'highlighted_text': f'text {i}',
                'start_offset': i * 10,
                'length': 5,
                'case': self.case,
                'user': self.user
            }
            for i in range(5)
        ]

        # Bulk create
        highlights = [Highlight(**data) for data in highlights_data]
        Highlight.objects.bulk_create(highlights)

        # Verify creation
        self.assertEqual(Highlight.objects.filter(case=self.case).count(), 5)

        # Bulk delete
        Highlight.objects.filter(case=self.case).delete()
        self.assertEqual(Highlight.objects.filter(case=self.case).count(), 0)
