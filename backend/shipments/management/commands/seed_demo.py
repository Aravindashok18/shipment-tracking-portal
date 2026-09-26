import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from branches.models import Branch
from shipments.models import STATUS_FLOW, Shipment, ShipmentItem, StatusUpdate
from shipments.services import responsible_branch

BRANCHES = [
    ("CHN", "Chennai Central", "Chennai", "12 Anna Salai, Chennai 600002", "044-2345-1100"),
    ("BLR", "Bengaluru Hub", "Bengaluru", "48 Residency Road, Bengaluru 560025", "080-4120-3300"),
    ("MUM", "Mumbai West", "Mumbai", "7 Link Road, Andheri West, Mumbai 400053", "022-2630-4400"),
    ("DEL", "Delhi North", "Delhi", "21 GT Karnal Road, Delhi 110033", "011-2765-5500"),
    ("HYD", "Hyderabad Gateway", "Hyderabad", "3 Begumpet Main Road, Hyderabad 500016", "040-2776-6600"),
]

CUSTOMERS = [
    ("priya@example.com", "Priya", "Raman", "9840012345"),
    ("rahul@example.com", "Rahul", "Mehta", "9820098765"),
]

ITEMS = [
    ("Documents", Decimal("0.50")),
    ("Laptop", Decimal("2.20")),
    ("Books", Decimal("1.80")),
    ("Clothes", Decimal("1.20")),
    ("Kitchen appliance", Decimal("4.50")),
    ("Mobile phone", Decimal("0.40")),
    ("Handicrafts", Decimal("2.75")),
]

RECEIVERS = ["Anita Sharma", "Karthik Iyer", "Fatima Khan", "Vikram Singh", "Meera Nair", "Arjun Reddy"]

DEMO_PASSWORD_ADMIN = "Admin@12345"
DEMO_PASSWORD_STAFF = "Staff@12345"
DEMO_PASSWORD_CUSTOMER = "Customer@123"


class Command(BaseCommand):
    help = "Create demo branches, users and shipments at every stage."

    def add_arguments(self, parser):
        parser.add_argument("--shipments", type=int, default=30)

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(42)

        branches = []
        for code, name, city, address, phone in BRANCHES:
            branch, _ = Branch.objects.update_or_create(
                code=code, defaults={"name": name, "city": city, "address": address, "phone": phone}
            )
            branches.append(branch)

        if not User.objects.filter(email="admin@shipment.dev").exists():
            User.objects.create_superuser("admin@shipment.dev", DEMO_PASSWORD_ADMIN, first_name="Admin")

        staff_by_branch = {}
        for branch in branches:
            email = f"staff.{branch.code.lower()}@shipment.dev"
            staff = User.objects.filter(email=email).first()
            if staff is None:
                staff = User.objects.create_user(
                    email, DEMO_PASSWORD_STAFF, first_name=branch.city, last_name="Staff",
                    role=User.Role.STAFF, branch=branch,
                )
            staff_by_branch[branch.id] = staff

        customers = []
        for email, first, last, phone in CUSTOMERS:
            customer = User.objects.filter(email=email).first()
            if customer is None:
                customer = User.objects.create_user(
                    email, DEMO_PASSWORD_CUSTOMER, first_name=first, last_name=last, phone=phone
                )
            customers.append(customer)

        now = timezone.now()
        for _ in range(options["shipments"]):
            origin, destination = rng.sample(branches, 2)
            customer = rng.choice(customers)
            service = rng.choice(["STANDARD", "STANDARD", "EXPRESS"])
            chosen = rng.sample(ITEMS, rng.randint(1, 3))
            items = [(desc, rng.randint(1, 3), weight) for desc, weight in chosen]
            total_weight = sum(weight * qty for _, qty, weight in items)
            charge, expected = Shipment.quote(service, total_weight)

            shipment = Shipment.objects.create(
                customer=customer,
                origin_branch=origin,
                destination_branch=destination,
                sender_name=customer.get_full_name(),
                sender_phone=customer.phone,
                sender_address=f"{rng.randint(1, 99)} {origin.city} Main Road, {origin.city}",
                receiver_name=rng.choice(RECEIVERS),
                receiver_phone=f"98{rng.randint(10000000, 99999999)}",
                receiver_address=f"{rng.randint(1, 99)} Park Street, {destination.city}",
                service_type=service,
                total_weight_kg=total_weight,
                charge=charge,
                expected_delivery=expected,
            )
            ShipmentItem.objects.bulk_create(
                [ShipmentItem(shipment=shipment, description=d, quantity=q, weight_kg=w) for d, q, w in items]
            )

            final_stage = rng.randint(0, len(STATUS_FLOW) - 1)
            started = now - timedelta(hours=rng.randint(6 * (final_stage + 1), 30 * (final_stage + 1)))
            updates = []
            for index, status in enumerate(STATUS_FLOW[: final_stage + 1]):
                branch = origin if index == 0 else responsible_branch(shipment, status)
                updates.append(
                    StatusUpdate(
                        shipment=shipment,
                        status=status,
                        branch=branch,
                        updated_by=customer if index == 0 else staff_by_branch[branch.id],
                        note="Shipment booked online" if index == 0 else "",
                        created_at=started + timedelta(hours=index * rng.randint(4, 20)),
                    )
                )
            StatusUpdate.objects.bulk_create(updates)
            Shipment.objects.filter(pk=shipment.pk).update(
                status=STATUS_FLOW[final_stage], created_at=started, updated_at=updates[-1].created_at
            )

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(branches)} branches and {options['shipments']} shipments."))
        self.stdout.write("Logins:")
        self.stdout.write(f"  admin     admin@shipment.dev / {DEMO_PASSWORD_ADMIN}")
        self.stdout.write(f"  staff     staff.chn@shipment.dev (one per branch) / {DEMO_PASSWORD_STAFF}")
        self.stdout.write(f"  customer  priya@example.com / {DEMO_PASSWORD_CUSTOMER}")
