from decimal import Decimal

from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from branches.models import Branch
from shipments.models import Shipment, ShipmentItem, Status, StatusUpdate

PASSWORD = "S3cure-pass!"


def make_branch(code, city=None):
    return Branch.objects.create(code=code, name=f"{city or code} Branch", city=city or code)


def make_user(email, role=User.Role.CUSTOMER, branch=None, **extra):
    return User.objects.create_user(email=email, password=PASSWORD, role=role, branch=branch, **extra)


def auth(client, user):
    """Attach a JWT for ``user`` to the test client."""
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")


def make_shipment(customer, origin, destination, status=Status.BOOKED):
    charge, expected = Shipment.quote("STANDARD", Decimal("2.00"))
    shipment = Shipment.objects.create(
        customer=customer,
        origin_branch=origin,
        destination_branch=destination,
        sender_name="Sender",
        sender_phone="9000000001",
        sender_address="1 Sender Street",
        receiver_name="Receiver",
        receiver_phone="9000000002",
        receiver_address="2 Receiver Road",
        total_weight_kg=Decimal("2.00"),
        charge=charge,
        expected_delivery=expected,
        status=status,
    )
    ShipmentItem.objects.create(shipment=shipment, description="Books", quantity=2, weight_kg=Decimal("1.00"))
    StatusUpdate.objects.create(shipment=shipment, status=Status.BOOKED, branch=origin, updated_by=customer)
    return shipment
