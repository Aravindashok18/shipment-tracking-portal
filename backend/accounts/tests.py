import jwt
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from config.test_utils import PASSWORD, auth, make_branch, make_user

from .models import User


class RegisterAndLoginTests(APITestCase):
    def test_register_creates_customer_and_returns_tokens(self):
        response = self.client.post(
            reverse("register"),
            {"email": "New@Example.com", "password": "Parcel-2024!", "first_name": "Asha"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["email"], "new@example.com")
        self.assertEqual(response.data["user"]["role"], "CUSTOMER")
        self.assertIn("access", response.data["tokens"])

    def test_register_ignores_requested_role(self):
        self.client.post(
            reverse("register"),
            {"email": "sneaky@example.com", "password": "Parcel-2024!", "first_name": "S", "role": "ADMIN"},
            format="json",
        )
        self.assertEqual(User.objects.get(email="sneaky@example.com").role, User.Role.CUSTOMER)

    def test_register_duplicate_email(self):
        make_user("taken@example.com")
        response = self.client.post(
            reverse("register"),
            {"email": "TAKEN@example.com", "password": "Parcel-2024!", "first_name": "T"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_register_rejects_weak_password(self):
        response = self.client.post(
            reverse("register"), {"email": "weak@example.com", "password": "12345678", "first_name": "W"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_user_and_role_claim(self):
        make_user("staff@example.com", role=User.Role.STAFF, branch=make_branch("CHN"))
        response = self.client.post(
            reverse("login"), {"email": "staff@example.com", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["role"], "STAFF")
        claims = jwt.decode(response.data["tokens"]["access"], options={"verify_signature": False})
        self.assertEqual(claims["role"], "STAFF")

    def test_login_wrong_password(self):
        make_user("someone@example.com")
        response = self.client.post(
            reverse("login"), {"email": "someone@example.com", "password": "nope"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        make_user("someone@example.com")
        login = self.client.post(reverse("login"), {"email": "someone@example.com", "password": PASSWORD}, format="json")
        response = self.client.post(reverse("token-refresh"), {"refresh": login.data["tokens"]["refresh"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_me_requires_token(self):
        self.assertEqual(self.client.get(reverse("me")).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_current_user(self):
        user = make_user("me@example.com", first_name="Me")
        auth(self.client, user)
        response = self.client.get(reverse("me"))
        self.assertEqual(response.data["email"], "me@example.com")


class AdminUserManagementTests(APITestCase):
    def setUp(self):
        self.branch = make_branch("BLR", "Bengaluru")
        self.admin = make_user("admin@example.com", role=User.Role.ADMIN)
        self.customer = make_user("cust@example.com")

    def test_only_admin_can_list_users(self):
        auth(self.client, self.customer)
        self.assertEqual(self.client.get(reverse("user-list")).status_code, status.HTTP_403_FORBIDDEN)
        auth(self.client, self.admin)
        response = self.client.get(reverse("user-list"), {"role": "customer"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([u["email"] for u in response.data["results"]], ["cust@example.com"])

    def test_promote_to_staff_requires_branch(self):
        auth(self.client, self.admin)
        url = reverse("user-update", args=[self.customer.pk])
        response = self.client.patch(url, {"role": "STAFF"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.patch(url, {"role": "STAFF", "branch": self.branch.pk}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["branch"]["code"], "BLR")

    def test_demoting_staff_clears_branch(self):
        staff = make_user("s@example.com", role=User.Role.STAFF, branch=self.branch)
        auth(self.client, self.admin)
        self.client.patch(reverse("user-update", args=[staff.pk]), {"role": "CUSTOMER"}, format="json")
        staff.refresh_from_db()
        self.assertIsNone(staff.branch)

    def test_admin_cannot_demote_self(self):
        auth(self.client, self.admin)
        response = self.client.patch(reverse("user-update", args=[self.admin.pk]), {"role": "CUSTOMER"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_is_not_allowed(self):
        auth(self.client, self.admin)
        response = self.client.put(reverse("user-update", args=[self.customer.pk]), {"role": "ADMIN"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
