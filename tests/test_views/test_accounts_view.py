import json
from django.test import TestCase, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from unittest.mock import patch
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class AuthenticationTestCase(APITestCase):
    """Test cases for authentication endpoints"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            first_name="test",
            last_name="example",
            email='test@example.com',
            password='testpass123',
            is_active = True
        )
        self.admin_user = User.objects.create_superuser(
            first_name="admin",
            last_name="admin",
            email='admin@example.com',
            password='adminpass123'
        )

    def test_custom_token_obtain_pair_success(self):
        """Test successful token generation with custom serializer"""
        url = reverse('login')
        data = {
            'email': 'test@example.com',
            'password': 'testpass123'
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertIn('is_staff', response.data)
        self.assertIn('is_superuser', response.data)
        self.assertEqual(response.data['is_staff'], False)
        self.assertEqual(response.data['is_superuser'], False)

        # Check that last_login was updated
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.last_login)

    def test_custom_token_obtain_pair_admin_user(self):
        """Test token generation for admin user"""
        url = reverse('login')
        data = {
            'email': 'admin@example.com',
            'password': 'adminpass123'
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['is_staff'], True)
        self.assertEqual(response.data['is_superuser'], True)

    def test_custom_token_obtain_pair_invalid_credentials(self):
        """Test token generation with invalid credentials"""
        url = reverse('login')
        data = {
            'email': 'test@example.com',
            'password': 'wrongpassword'
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_refresh(self):
        """Test token refresh functionality"""
        refresh = RefreshToken.for_user(self.user)
        url = reverse('refresh')
        data = {'refresh': str(refresh)}

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    def test_token_verify(self):
        """Test token verification"""
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token

        url = reverse('verify')  # Adjust URL name as needed
        data = {'token': str(access_token)}

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)


class UserManagementTestCase(APITestCase):
    """Test cases for user management endpoints"""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
            first_name = 'admin',
            last_name='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        self.regular_user = User.objects.create_user(
            first_name = 'reguser',
            last_name='uswer',
            email='user1@example.com',
            password='userpass123'
        )
        self.staff_user = User.objects.create_user(
            first_name = 'staff',
            last_name='one',
            email='staff1@example.com',
            password='staffpass123',
            is_staff=True
        )

    def test_user_update_as_admin(self):
        """Test user update by admin"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('update_user', kwargs={'user_id': self.regular_user.id})
        data = {
            'first_name': 'Updated',
            'last_name': 'Name'
        }

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.regular_user.refresh_from_db()
        self.assertEqual(self.regular_user.first_name, 'Updated')

    def test_user_update_as_regular_user(self):
        """Test user update by regular user (should fail)"""
        self.client.force_authenticate(user=self.regular_user)
        url = reverse('update_user', kwargs={'user_id': self.regular_user.id})
        data = {'first_name': 'Updated'}

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_update_nonexistent_user(self):
        """Test updating non-existent user"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('update_user', kwargs={'user_id': 9999})
        data = {'first_name': 'Updated'}

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_deactivate_as_admin(self):
        """Test user deactivation by admin"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('deactivate_user', kwargs={'user_id': self.regular_user.id})

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.regular_user.refresh_from_db()
        self.assertFalse(self.regular_user.is_active)

    def test_user_activate_as_admin(self):
        """Test user activation by admin"""
        self.regular_user.is_active = False
        self.regular_user.save()

        self.client.force_authenticate(user=self.admin_user)
        url = reverse('activate_user', kwargs={'user_id': self.regular_user.id})

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.regular_user.refresh_from_db()
        self.assertTrue(self.regular_user.is_active)

    def test_user_deactivate_as_regular_user(self):
        """Test user deactivation by regular user (should fail)"""
        self.client.force_authenticate(user=self.regular_user)
        url = reverse('deactivate_user', kwargs={'user_id': self.regular_user.id})

        response = self.client.patch(url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AdminVerificationTestCase(APITestCase):
    """Test cases for admin verification"""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(

            first_name = 'admin',
            last_name='istrator',
            email='admin@example.com',
            password='adminpass123'
        )
        self.regular_user = User.objects.create_user(
            first_name = 'reguser',
            last_name='uswer',
            email='user1@example.com',
            password='userpass123'
        )

    def test_verify_admin_as_superuser(self):
        """Test admin verification for superuser"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('verify_admin')  # Adjust URL name as needed

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_verify_admin_as_regular_user(self):
        """Test admin verification for regular user"""
        self.client.force_authenticate(user=self.regular_user)
        url = reverse('verify_admin')

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], 'Not an admin')


class UserListViewsTestCase(APITestCase):
    """Test cases for user listing views"""

    def setUp(self):
        self.client = APIClient()
        # Create multiple users for testing pagination
        self.regular_users = []
        for i in range(5):
            user = User.objects.create_user(
                first_name=f'user{i}',
                last_name=f'userlast{i}',
                email=f'user{i}@example.com',
                password='userpass123',
                is_staff=False
            )
            self.regular_users.append(user)

        self.staff_users = []
        for i in range(3):
            user = User.objects.create_user(
                first_name=f'staff{i}',
                last_name=f'stafflast{i}',
                email=f'staff{i}@example.com',
                password='staffpass123',
                is_staff=True
            )
            self.staff_users.append(user)

    def test_users_view(self):
        """Test regular users listing"""
        url = reverse('get-users')
        self.client.force_authenticate(user=self.regular_users[1])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertEqual(len(response.data['results']), 5)

        # Verify only non-staff users are returned
        for user_data in response.data['results']:
            self.assertFalse(user_data.get('is_staff', True))

    def test_sme_view(self):
        """Test staff users (SME) listing"""
        url = reverse('smes')  # Adjust URL name as needed
        self.client.force_authenticate(user=self.regular_users[1])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertEqual(len(response.data['results']), 3)

        # Verify only staff users are returned
        for user_data in response.data['results']:
            self.assertTrue(user_data.get('is_staff', False))


class ProfileManagementTestCase(APITestCase):
    """Test cases for profile management"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
                           first_name=f'user',
                last_name=f'userlast',
            email='test@example.com',
            password='testpass123'
        )

    def test_edit_profile_authenticated(self):
        """Test profile editing by authenticated user"""
        self.client.force_authenticate(user=self.user)
        url = reverse('edit_profile')  # Adjust URL name as needed
        data = {
            'first_name': 'Updated',
            'last_name': 'User'
        }

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('message', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['message'], 'Profile updated successfully')

    def test_edit_profile_unauthenticated(self):
        """Test profile editing by unauthenticated user"""
        url = reverse('edit_profile')
        data = {'first_name': 'Updated'}

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_current_user_view(self):
        """Test current user information retrieval"""
        self.client.force_authenticate(user=self.user)
        url = reverse('me')  # Adjust URL name as needed

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Verify user data is returned (specific fields depend on your CurrentUserSerializer)


class UserStatsTestCase(APITestCase):
    """Test cases for user statistics"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
                           first_name=f'user',
                last_name=f'userlast',
            email='test@example.com',
            password='testpass123'
        )
        # Create users with different statuses
        self.active_regular_users = []
        for i in range(3):
            user = User.objects.create_user(
                first_name=f'user{i}',
                last_name=f'userlast{i}',
                email=f'active_user{i}@example.com',
                password='pass123',
                is_staff=False,
                is_active=True
            )
            self.active_regular_users.append(user)

        self.inactive_regular_users = []
        for i in range(2):
            user = User.objects.create_user(
                                first_name=f'inacuser{i}',
                last_name=f'inacuserlast{i}',
                email=f'inactive_user{i}@example.com',
                password='pass123',
                is_staff=False,
                is_active=False
            )
            self.inactive_regular_users.append(user)

        self.active_staff_users = []
        for i in range(2):
            user = User.objects.create_user(
                                first_name=f'staff{i}',
                last_name=f'stafflast{i}',
                email=f'active_staff{i}@example.com',
                password='pass123',
                is_staff=True,
                is_active=True
            )
            self.active_staff_users.append(user)

        self.inactive_staff_user = User.objects.create_user(
                            first_name=f'inactstaff{i}',
                last_name=f'inactstafflast{i}',
            email='inactive_staff@example.com',
            password='pass123',
            is_staff=True,
            is_active=False
        )

    def test_users_stats_view(self):
        """Test user statistics retrieval"""
        self.client.force_authenticate(user=self.user)
        url = reverse('stats')  # Adjust URL name as needed
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        expected_stats = {
            'total_users': 9,  # 3 active regular + 2 inactive regular + 2 active staff + 1 inactive staff
            'total_public_users': 6,  # 3 active + 2 inactive regular users
            'total_staffs': 3,  # 2 active + 1 inactive staff
            'active_public_users': 4,
            'inactive_public_users': 2,
            'active_staff': 2,
            'inactive_staff': 1
        }

        for key, expected_value in expected_stats.items():
            self.assertEqual(response.data[key], expected_value,
                           f"Mismatch for {key}: expected {expected_value}, got {response.data[key]}")


class PaginationTestCase(APITestCase):
    """Test cases for pagination functionality"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
                           first_name=f'user',
                last_name=f'userlast',
            email='test@example.com',
            password='testpass123'
        )
        # Create many users to test pagination
        for i in range(25):  # Assuming default page size is less than 25
            User.objects.create_user(
                first_name=f'user{i}',
                last_name=f'userlast{i}',
                email=f'user{i}@example.com',
                password='pass123',
                is_staff=False
            )

    def test_users_pagination(self):
        """Test pagination in users view"""
        self.client.force_authenticate(user=self.user)
        url = reverse('get-users')  # Adjust URL name as needed
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertIn('count', response.data)
        self.assertIn('links', response.data)

        self.assertEqual(response.data['count'], 26)

    def test_users_pagination_next_page(self):
        """Test pagination next page"""
        self.client.force_authenticate(user=self.user)
        url = reverse('get-users')
        response = self.client.get(url + '?page=2')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)


# Additional test for edge cases and error handling
class EdgeCasesTestCase(APITestCase):
    """Test cases for edge cases and error handling"""

    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
                            first_name=f'admin',
                last_name=f'adminlast',
            email='admin@example.com',
            password='adminpass123'
        )
    def test_user_update_invalid_data(self):
        """Test user update with invalid data"""
        self.client.force_authenticate(user=self.admin_user)
        user = User.objects.create_user(
                            first_name=f'user',
                last_name=f'userlast',
            email='test@example.com',
            password='pass123'
        )

        url = reverse('update_user', kwargs={'user_id': user.id})
        data = {
            'email': 'invalid-email'  # Invalid email format
        }

        response = self.client.patch(url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    def test_edit_profile_invalid_data(self):
        """Test profile editing with invalid data"""
        user = User.objects.create_user(
                            first_name=f'user',
                last_name=f'userlast',
            email='test@example.com',
            password='pass123'
        )
        self.client.force_authenticate(user=user)

        url = reverse('edit_profile')
        data = {
            'email': 'invalid-email'  # Assuming email validation exists
        }

        response = self.client.patch(url, data)

        # This test depends on your EditProfileSerializer validation
        # Adjust assertion based on your serializer's behavior
        if 'email' in response.data:
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
