from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from config.test_utils import auth, make_branch, make_user


class BranchTests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin@example.com", role=User.Role.ADMIN)
        self.customer = make_user("cust@example.com")
        self.active = make_branch("CHN", "Chennai")
        self.closed = make_branch("OLD", "Oldtown")
        self.closed.is_active = False
        self.closed.save()

    def test_customers_only_see_active_branches(self):
        auth(self.client, self.customer)
        response = self.client.get(reverse("branch-list"))
        self.assertEqual([b["code"] for b in response.data], ["CHN"])

    def test_admin_sees_all_branches(self):
        auth(self.client, self.admin)
        response = self.client.get(reverse("branch-list"))
        self.assertEqual(len(response.data), 2)

    def test_only_admin_can_create_branch(self):
        payload = {"code": "pune", "name": "Pune East", "city": "Pune"}
        auth(self.client, self.customer)
        self.assertEqual(self.client.post(reverse("branch-list"), payload).status_code, status.HTTP_403_FORBIDDEN)

        auth(self.client, self.admin)
        response = self.client.post(reverse("branch-list"), payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["code"], "PUNE")

    def test_admin_can_deactivate_branch(self):
        auth(self.client, self.admin)
        response = self.client.patch(reverse("branch-update", args=[self.active.pk]), {"is_active": False})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["is_active"])
