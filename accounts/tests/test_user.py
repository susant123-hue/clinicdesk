from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import User
from accounts.tests.factories import UserFactory

TEST_PASSWORD = "StrongPass123!"  # noqa: S105


class UserModelTests(TestCase):
    def test_password_is_hashed(self):
        user = UserFactory()
        self.assertNotEqual(user.password, "TestPass123!")
        self.assertTrue(user.check_password("TestPass123!"))

    def test_email_is_normalized(self):
        user = User.objects.create_user(
            email="  Susant@Example.com  ",
            password=TEST_PASSWORD,
        )
        self.assertEqual(user.email, "susant@example.com")

    def test_empty_email_is_rejected(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(
                email="   ",
                password=TEST_PASSWORD,
            )

    def test_superuser_has_correct_permissions(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password=TEST_PASSWORD,
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_superuser_cannot_have_is_staff_false(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin2@example.com",
                password=TEST_PASSWORD,
                is_staff=False,
            )

    def test_superuser_cannot_have_is_superuser_false(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin3@example.com",
                password=TEST_PASSWORD,
                is_superuser=False,
            )

    def test_database_rejects_case_insensitive_duplicate_email(self):
        User.objects.create_user(
            email="duplicate@example.com",
            password=TEST_PASSWORD,
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(
                email="DUPLICATE@example.com",
                password=TEST_PASSWORD,
            )

    def test_user_factory_creates_unique_users(self):
        user1 = UserFactory()
        user2 = UserFactory()

        self.assertNotEqual(user1.email, user2.email)
        self.assertTrue(user1.check_password("TestPass123!"))
        self.assertTrue(user2.check_password("TestPass123!"))
