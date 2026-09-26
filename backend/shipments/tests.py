from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from config.test_utils import auth, make_branch, make_shipment, make_user

from .models import STATUS_FLOW, Shipment, Status


class ShipmentTestCase(APITestCase):
    def setUp(self):
        self.chennai = make_branch("CHN", "Chennai")
        self.bengaluru = make_branch("BLR", "Bengaluru")
        self.mumbai = make_branch("MUM", "Mumbai")

        self.admin = make_user("admin@example.com", role=User.Role.ADMIN)
        self.chennai_staff = make_user("chn@example.com", role=User.Role.STAFF, branch=self.chennai)
        self.bengaluru_staff = make_user("blr@example.com", role=User.Role.STAFF, branch=self.bengaluru)
        self.mumbai_staff = make_user("mum@example.com", role=User.Role.STAFF, branch=self.mumbai)
        self.priya = make_user("priya@example.com", first_name="Priya")
        self.rahul = make_user("rahul@example.com", first_name="Rahul")

    def booking_payload(self, **overrides):
        payload = {
            "origin_branch": self.chennai.pk,
            "destination_branch": self.bengaluru.pk,
            "sender_name": "Priya Raman",
            "sender_phone": "9840012345",
            "sender_address": "12 Anna Salai, Chennai",
            "receiver_name": "Karthik Iyer",
            "receiver_phone": "9876543210",
            "receiver_address": "48 Residency Road, Bengaluru",
            "service_type": "EXPRESS",
            "items": [
                {"description": "Laptop", "quantity": 1, "weight_kg": "2.20"},
                {"description": "Books", "quantity": 2, "weight_kg": "1.00"},
            ],
        }
        payload.update(overrides)
        return payload

    def advance(self, user, shipment, new_status, note=""):
        auth(self.client, user)
        return self.client.post(
            reverse("shipment-status", args=[shipment.pk]), {"status": new_status, "note": note}, format="json"
        )


class BookingTests(ShipmentTestCase):
    def test_customer_books_shipment(self):
        auth(self.client, self.priya)
        response = self.client.post(reverse("shipment-list"), self.booking_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        body = response.data
        self.assertTrue(body["tracking_number"].startswith("SP"))
        self.assertEqual(body["status"], "BOOKED")
        self.assertEqual(Decimal(body["total_weight_kg"]), Decimal("4.20"))
        # Express: 120 base + 40/kg * 4.2
        self.assertEqual(Decimal(body["charge"]), Decimal("288.00"))
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual([h["status"] for h in body["history"]], ["BOOKED"])
        self.assertEqual(body["history"][0]["branch"]["code"], "CHN")

    def test_origin_and_destination_must_differ(self):
        auth(self.client, self.priya)
        payload = self.booking_payload(destination_branch=self.chennai.pk)
        response = self.client.post(reverse("shipment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("destination_branch", response.data)

    def test_needs_at_least_one_item(self):
        auth(self.client, self.priya)
        response = self.client.post(reverse("shipment-list"), self.booking_payload(items=[]), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("items", response.data)

    def test_item_weight_must_be_positive(self):
        auth(self.client, self.priya)
        items = [{"description": "Air", "quantity": 1, "weight_kg": "0"}]
        response = self.client.post(reverse("shipment-list"), self.booking_payload(items=items), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_branch_cannot_be_used(self):
        self.mumbai.is_active = False
        self.mumbai.save()
        auth(self.client, self.priya)
        payload = self.booking_payload(destination_branch=self.mumbai.pk)
        response = self.client.post(reverse("shipment-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_staff_cannot_book(self):
        auth(self.client, self.chennai_staff)
        response = self.client.post(reverse("shipment-list"), self.booking_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_cannot_book(self):
        response = self.client.post(reverse("shipment-list"), self.booking_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class VisibilityTests(ShipmentTestCase):
    def setUp(self):
        super().setUp()
        self.chn_to_blr = make_shipment(self.priya, self.chennai, self.bengaluru)
        self.blr_to_mum = make_shipment(self.rahul, self.bengaluru, self.mumbai)
        self.mum_to_chn = make_shipment(self.rahul, self.mumbai, self.chennai)

    def listed_ids(self, user, **params):
        auth(self.client, user)
        return {row["id"] for row in self.client.get(reverse("shipment-list"), params).data["results"]}

    def test_customer_sees_only_own(self):
        self.assertEqual(self.listed_ids(self.priya), {self.chn_to_blr.pk})

    def test_staff_sees_incoming_and_outgoing_for_branch(self):
        self.assertEqual(self.listed_ids(self.chennai_staff), {self.chn_to_blr.pk, self.mum_to_chn.pk})
        self.assertEqual(self.listed_ids(self.chennai_staff, direction="incoming"), {self.mum_to_chn.pk})

    def test_admin_sees_everything(self):
        self.assertEqual(len(self.listed_ids(self.admin)), 3)

    def test_filter_by_status_and_search(self):
        Shipment.objects.filter(pk=self.blr_to_mum.pk).update(status=Status.IN_TRANSIT)
        self.assertEqual(self.listed_ids(self.admin, status="in_transit"), {self.blr_to_mum.pk})
        tracking = self.chn_to_blr.tracking_number
        self.assertEqual(self.listed_ids(self.admin, search=tracking.lower()), {self.chn_to_blr.pk})

    def test_customer_cannot_open_someone_elses_shipment(self):
        auth(self.client, self.priya)
        response = self.client.get(reverse("shipment-detail", args=[self.blr_to_mum.pk]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_detail_includes_items_and_timeline_stages(self):
        auth(self.client, self.priya)
        response = self.client.get(reverse("shipment-detail", args=[self.chn_to_blr.pk]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["stages"]), 6)
        self.assertEqual(response.data["next_status"], "PICKED_UP")
        self.assertEqual(response.data["items"][0]["description"], "Books")


class StatusFlowTests(ShipmentTestCase):
    def setUp(self):
        super().setUp()
        self.shipment = make_shipment(self.priya, self.chennai, self.bengaluru)

    def test_origin_staff_records_pickup(self):
        response = self.advance(self.chennai_staff, self.shipment, "PICKED_UP", "Collected from sender")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["status"], "PICKED_UP")
        latest = response.data["history"][-1]
        self.assertEqual(latest["branch"]["code"], "CHN")
        self.assertEqual(latest["note"], "Collected from sender")

    def test_cannot_skip_a_stage(self):
        response = self.advance(self.chennai_staff, self.shipment, "IN_TRANSIT")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.shipment.refresh_from_db()
        self.assertEqual(self.shipment.status, "BOOKED")

    def test_destination_staff_cannot_record_pickup(self):
        response = self.advance(self.bengaluru_staff, self.shipment, "PICKED_UP")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unrelated_branch_staff_gets_404(self):
        response = self.advance(self.mumbai_staff, self.shipment, "PICKED_UP")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_customer_cannot_update_status(self):
        response = self.advance(self.priya, self.shipment, "PICKED_UP")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_full_journey_through_six_stages(self):
        steps = [
            (self.chennai_staff, "PICKED_UP"),
            (self.chennai_staff, "IN_TRANSIT"),
            (self.bengaluru_staff, "AT_DESTINATION"),
            (self.bengaluru_staff, "OUT_FOR_DELIVERY"),
            (self.bengaluru_staff, "DELIVERED"),
        ]
        for user, new_status in steps:
            response = self.advance(user, self.shipment, new_status)
            self.assertEqual(response.status_code, status.HTTP_200_OK, (new_status, response.data))

        self.assertEqual([h["status"] for h in response.data["history"]], STATUS_FLOW)
        self.assertIsNone(response.data["next_status"])

        again = self.advance(self.admin, self.shipment, "DELIVERED")
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_can_update_any_stage(self):
        response = self.advance(self.admin, self.shipment, "PICKED_UP")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class PublicTrackingTests(ShipmentTestCase):
    def test_track_without_login_hides_personal_details(self):
        shipment = make_shipment(self.priya, self.chennai, self.bengaluru)
        response = self.client.get(reverse("track", args=[shipment.tracking_number.lower()]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["origin_city"], "Chennai")
        self.assertEqual(response.data["history"][0]["status"], "BOOKED")
        for private in ("receiver_name", "receiver_phone", "sender_address", "customer_name"):
            self.assertNotIn(private, response.data)

    def test_unknown_tracking_number(self):
        response = self.client.get(reverse("track", args=["SP0000NOPE"]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class DashboardTests(ShipmentTestCase):
    def create_many(self, count):
        routes = [(self.chennai, self.bengaluru), (self.bengaluru, self.mumbai), (self.mumbai, self.chennai)]
        for i in range(count):
            origin, destination = routes[i % len(routes)]
            shipment = make_shipment(self.priya if i % 2 else self.rahul, origin, destination)
            if i % 3 == 0:
                self.advance(self.admin, shipment, "PICKED_UP")
        self.client.credentials()

    def test_counts_by_stage_for_admin(self):
        self.create_many(9)
        auth(self.client, self.admin)
        counts = self.client.get(reverse("dashboard")).data["counts"]
        self.assertEqual(counts["total"], 9)
        self.assertEqual(counts["PICKED_UP"], 3)
        self.assertEqual(counts["BOOKED"], 6)
        self.assertEqual(counts["DELIVERED"], 0)

    def test_counts_are_scoped_to_customer(self):
        self.create_many(9)
        auth(self.client, self.priya)
        data = self.client.get(reverse("dashboard")).data
        self.assertEqual(data["counts"]["total"], 4)
        self.assertTrue(all(row["customer_name"] == "Priya" for row in data["recent"]))

    def test_dashboard_uses_four_queries(self):
        """Auth user + stage counts + shipments (with joins) + prefetched history."""
        self.create_many(25)
        auth(self.client, self.admin)
        with self.assertNumQueries(4):
            response = self.client.get(reverse("dashboard"))
        self.assertEqual(len(response.data["recent"]), 10)
        self.assertIsNotNone(response.data["recent"][0]["last_update"])

    def test_query_count_does_not_grow_with_data(self):
        self.create_many(3)
        auth(self.client, self.chennai_staff)
        with self.assertNumQueries(4):
            self.client.get(reverse("dashboard"))
        self.create_many(12)
        auth(self.client, self.chennai_staff)
        with self.assertNumQueries(4):
            self.client.get(reverse("dashboard"))
