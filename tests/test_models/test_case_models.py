from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from datetime import date, datetime
from unittest.mock import patch
import uuid

from case.models import (
    PracticeArea, Case, CaseCitation, RecentlyOpenedCase,
    ExternalPrecedingCase, Keyword, CaseSummary
)

User = get_user_model()


class PracticeAreaModelTest(TestCase):
    def setUp(self):
        self.practice_area = PracticeArea.objects.create(name="Criminal Law")

    def test_practice_area_creation(self):
        self.assertEqual(self.practice_area.name, "Criminal Law")
        self.assertEqual(str(self.practice_area), "Criminal Law")

    def test_practice_area_max_length(self):
        long_name = "A" * 101  # Exceeds max_length of 100
        with self.assertRaises(Exception):
            PracticeArea.objects.create(name=long_name)


class CaseModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.practice_area = PracticeArea.objects.create(name="Civil Law")

        self.case_data = {
            'id': 'test-case-001',
            'primary_title': 'Test Case Title',
            'primary_case_number': 'GR-123456',
            'decision_date': date(2023, 1, 15),
            'full_text': 'This is the full text of the case.',
            'ponente': 'Justice Smith',
            'division': 'First Division'
        }

    def test_case_creation(self):
        case = Case.objects.create(**self.case_data)
        self.assertEqual(case.primary_title, 'Test Case Title')
        self.assertEqual(case.primary_case_number, 'GR-123456')
        self.assertEqual(case.status, 'raw')  # Default status
        self.assertEqual(case.views, 0)  # Default views
        self.assertFalse(case.is_linked)  # Default is_linked
        self.assertFalse(case.is_assigned)  # Default is_assigned

    def test_case_str_method(self):
        case = Case.objects.create(**self.case_data)
        expected_str = f"GR-123456 |  {date(2023, 1, 15)}"
        self.assertEqual(str(case), expected_str)

    def test_case_slug_generation(self):
        case = Case.objects.create(**self.case_data)
        expected_slug = "gr-123456-january-15-2023"
        self.assertEqual(case.slug, expected_slug)

    def test_case_uuid_generation(self):
        case = Case.objects.create(**self.case_data)
        self.assertIsNotNone(case.uuid)
        self.assertIsInstance(case.uuid, uuid.UUID)

    def test_case_unique_constraint(self):
        # Create first case
        Case.objects.create(**self.case_data)

        # Try to create duplicate case with same primary_case_number and decision_date
        duplicate_data = self.case_data.copy()
        duplicate_data['id'] = 'test-case-002'

        with self.assertRaises(IntegrityError):
            Case.objects.create(**duplicate_data)

    def test_case_clean_validation(self):
        # Create first case
        case1 = Case.objects.create(**self.case_data)

        # Create second case with same case number and date
        case2_data = self.case_data.copy()
        case2_data['id'] = 'test-case-002'
        case2 = Case(**case2_data)

        with self.assertRaises(ValidationError):
            case2.clean()

    def test_case_practice_areas_relationship(self):
        case = Case.objects.create(**self.case_data)
        case.practice_areas.add(self.practice_area)

        self.assertIn(self.practice_area, case.practice_areas.all())

    def test_case_bookmarked_by_relationship(self):
        case = Case.objects.create(**self.case_data)
        case.bookmarked_by.add(self.user)

        self.assertIn(self.user, case.bookmarked_by.all())
        self.assertIn(case, self.user.bookmarked_cases.all())

    def test_case_preceding_case_relationship(self):
        preceding_case = Case.objects.create(
            id='preceding-case',
            primary_title='Preceding Case',
            primary_case_number='GR-000001',
            decision_date=date(2022, 12, 1),
            full_text='Preceding case text'
        )

        case_data = self.case_data.copy()
        case_data['preceding_case'] = preceding_case
        case_data['relationship_to_preceding_case'] = 'Appeals the decision'

        case = Case.objects.create(**case_data)

        self.assertEqual(case.preceding_case, preceding_case)
        self.assertEqual(case.relationship_to_preceding_case, 'Appeals the decision')

    def test_case_status_choices(self):
        valid_statuses = ['live', 'raw', 'processing', 'onhold']

        for status in valid_statuses:
            case_data = self.case_data.copy()
            case_data['id'] = f'case-{status}'
            case_data['status'] = status
            case = Case.objects.create(**case_data)
            self.assertEqual(case.status, status)


class CaseCitationModelTest(TestCase):
    def setUp(self):
        self.citing_case = Case.objects.create(
            id='citing-case',
            primary_title='Citing Case',
            primary_case_number='GR-111111',
            decision_date=date(2023, 6, 1),
            full_text='Citing case text'
        )

        self.cited_case = Case.objects.create(
            id='cited-case',
            primary_title='Cited Case',
            primary_case_number='GR-222222',
            decision_date=date(2022, 3, 15),
            full_text='Cited case text'
        )

    def test_case_citation_creation(self):
        citation = CaseCitation.objects.create(
            citing_case=self.citing_case,
            cited_case=self.cited_case,
            treatment='cited',
            citation_type='primary',
            ref_text='Page 15'
        )

        self.assertEqual(citation.citing_case, self.citing_case)
        self.assertEqual(citation.cited_case, self.cited_case)
        self.assertEqual(citation.treatment, 'cited')

    def test_case_citation_relationships(self):
        citation = CaseCitation.objects.create(
            citing_case=self.citing_case,
            cited_case=self.cited_case,
            treatment='discussed'
        )

        # Test reverse relationships
        self.assertIn(citation, self.citing_case.citations_made.all())
        self.assertIn(citation, self.cited_case.citations_received.all())

    def test_case_citation_treatment_choices(self):
        valid_treatments = ['cited', 'discussed', 'criticized', 'overruled_by_law', 'overruled']

        for treatment in valid_treatments:
            citation = CaseCitation.objects.create(
                citing_case=self.citing_case,
                cited_case=self.cited_case,
                treatment=treatment
            )
            self.assertEqual(citation.treatment, treatment)


class RecentlyOpenedCaseModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

        self.case = Case.objects.create(
            id='recent-case',
            primary_title='Recent Case',
            primary_case_number='GR-333333',
            decision_date=date(2023, 8, 1),
            full_text='Recent case text'
        )

    def test_recently_opened_case_creation(self):
        recent_case = RecentlyOpenedCase.objects.create(
            user=self.user,
            case=self.case
        )

        self.assertEqual(recent_case.user, self.user)
        self.assertEqual(recent_case.case, self.case)
        self.assertIsNotNone(recent_case.first_viewed)
        self.assertIsNotNone(recent_case.last_viewed)

    def test_recently_opened_case_auto_timestamps(self):
        with patch('django.utils.timezone.now') as mock_now:
            mock_time = datetime(2023, 1, 1, 12, 0, 0)
            mock_now.return_value = mock_time

            recent_case = RecentlyOpenedCase.objects.create(
                user=self.user,
                case=self.case
            )

            self.assertEqual(recent_case.first_viewed, mock_time)
            self.assertEqual(recent_case.last_viewed, mock_time)


class ExternalPrecedingCaseModelTest(TestCase):
    def setUp(self):
        self.related_case = Case.objects.create(
            id='main-case',
            primary_title='Main Case',
            primary_case_number='GR-444444',
            decision_date=date(2023, 9, 1),
            full_text='Main case text'
        )

    def test_external_preceding_case_creation(self):
        external_case = ExternalPrecedingCase.objects.create(
            related_case=self.related_case,
            primary_title='External Preceding Case',
            primary_case_number='GR-555555',
            decision_date=date(2022, 5, 1),
            ponente='Justice Johnson',
            division='Second Division',
            fallo='Case disposed'
        )

        self.assertEqual(external_case.related_case, self.related_case)
        self.assertEqual(external_case.primary_title, 'External Preceding Case')
        self.assertEqual(external_case.primary_case_number, 'GR-555555')

    def test_external_preceding_case_relationship(self):
        external_case = ExternalPrecedingCase.objects.create(
            related_case=self.related_case,
            primary_title='External Case',
            primary_case_number='GR-666666',
            decision_date=date(2021, 1, 1)
        )

        self.assertIn(external_case, self.related_case.external_preceding_cases.all())


class KeywordModelTest(TestCase):
    def setUp(self):
        self.case = Case.objects.create(
            id='keyword-case',
            primary_title='Keyword Case',
            primary_case_number='GR-777777',
            decision_date=date(2023, 10, 1),
            full_text='Case with keywords'
        )

    def test_keyword_creation(self):
        keyword = Keyword.objects.create(
            text='constitutional law',
            case=self.case
        )

        self.assertEqual(keyword.text, 'constitutional law')
        self.assertEqual(keyword.case, self.case)

    def test_keyword_relationship(self):
        keyword1 = Keyword.objects.create(text='civil rights', case=self.case)
        keyword2 = Keyword.objects.create(text='due process', case=self.case)

        keywords = self.case.keywords.all()
        self.assertIn(keyword1, keywords)
        self.assertIn(keyword2, keywords)
        self.assertEqual(keywords.count(), 2)


class CaseSummaryModelTest(TestCase):
    def setUp(self):
        self.case = Case.objects.create(
            id='summary-case',
            primary_title='Summary Case',
            primary_case_number='GR-888888',
            decision_date=date(2023, 11, 1),
            full_text='Case with summary'
        )

    def test_case_summary_creation(self):
        summary = CaseSummary.objects.create(
            case=self.case,
            general='General overview',
            key_facts='Key facts of the case',
            legal_issues='Legal issues presented',
            decision='Court decision',
            relevant_principles='Legal principles',
            implications='Case implications'
        )

        self.assertEqual(summary.case, self.case)
        self.assertEqual(summary.general, 'General overview')
        self.assertEqual(summary.key_facts, 'Key facts of the case')

    def test_case_summary_one_to_one_relationship(self):
        summary = CaseSummary.objects.create(
            case=self.case,
            key_facts='Facts',
            legal_issues='Issues',
            decision='Decision',
            relevant_principles='Principles',
            implications='Implications'
        )

        # Test reverse relationship
        self.assertEqual(self.case.summary, summary)

        # Test that only one summary can exist per case
        with self.assertRaises(IntegrityError):
            CaseSummary.objects.create(
                case=self.case,
                key_facts='Other facts',
                legal_issues='Other issues',
                decision='Other decision',
                relevant_principles='Other principles',
                implications='Other implications'
            )


class CaseModelAdvancedTest(TestCase):
    def setUp(self):
        self.case_data = {
            'id': 'advanced-case',
            'primary_title': 'Advanced Test Case',
            'primary_case_number': 'GR-999999',
            'decision_date': date(2023, 12, 1),
            'full_text': 'Advanced case text'
        }

    def test_case_slug_with_special_characters(self):
        case_data = self.case_data.copy()
        case_data['primary_case_number'] = 'GR-123,456'
        case = Case.objects.create(**case_data)

        # Should remove comma and convert to lowercase
        expected_slug = "gr-123456-december-01-2023"
        self.assertEqual(case.slug, expected_slug)

    def test_case_without_slug_data(self):
        # Test case creation without slug-generating data
        case_data = self.case_data.copy()
        case_data.pop('primary_case_number', None)
        case = Case.objects.create(**case_data)

        self.assertIsNone(case.slug)

    def test_case_view_counter(self):
        case = Case.objects.create(**self.case_data)

        # Simulate incrementing views
        case.views += 1
        case.save()

        case.refresh_from_db()
        self.assertEqual(case.views, 1)

    def test_case_boolean_fields_default_values(self):
        case = Case.objects.create(**self.case_data)

        self.assertFalse(case.is_linked)
        self.assertFalse(case.is_assigned)

    def test_case_auto_timestamps(self):
        case = Case.objects.create(**self.case_data)

        self.assertIsNotNone(case.migrated_at)
        self.assertIsNotNone(case.updated_at)

        # Test that updated_at changes on save
        original_updated = case.updated_at
        case.views = 5
        case.save()

        case.refresh_from_db()
        self.assertNotEqual(case.updated_at, original_updated)
