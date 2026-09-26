import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Status(models.TextChoices):
    BOOKED = "BOOKED", "Booked"
    PICKED_UP = "PICKED_UP", "Picked up"
    IN_TRANSIT = "IN_TRANSIT", "In transit"
    AT_DESTINATION = "AT_DESTINATION", "Reached destination branch"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY", "Out for delivery"
    DELIVERED = "DELIVERED", "Delivered"


# The six stages in the order a consignment moves through them.
STATUS_FLOW = [choice.value for choice in Status]


class ServiceType(models.TextChoices):
    STANDARD = "STANDARD", "Standard"
    EXPRESS = "EXPRESS", "Express"


PRICING = {
    # service: (base charge, per-kg charge, days to deliver)
    ServiceType.STANDARD: (Decimal("60.00"), Decimal("25.00"), 5),
    ServiceType.EXPRESS: (Decimal("120.00"), Decimal("40.00"), 2),
}


def generate_tracking_number():
    return f"SP{timezone.now():%y%m}{secrets.token_hex(3).upper()}"


class Shipment(models.Model):
    tracking_number = models.CharField(max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="shipments")
    origin_branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="outgoing_shipments"
    )
    destination_branch = models.ForeignKey(
        "branches.Branch", on_delete=models.PROTECT, related_name="incoming_shipments"
    )

    sender_name = models.CharField(max_length=120)
    sender_phone = models.CharField(max_length=20)
    sender_address = models.TextField()
    receiver_name = models.CharField(max_length=120)
    receiver_phone = models.CharField(max_length=20)
    receiver_address = models.TextField()

    service_type = models.CharField(max_length=10, choices=ServiceType.choices, default=ServiceType.STANDARD)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.BOOKED, db_index=True)
    total_weight_kg = models.DecimalField(max_digits=8, decimal_places=2)
    charge = models.DecimalField(max_digits=10, decimal_places=2)
    expected_delivery = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "shipments"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["origin_branch", "status"]),
            models.Index(fields=["destination_branch", "status"]),
        ]

    def __str__(self):
        return self.tracking_number

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = self._unique_tracking_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _unique_tracking_number():
        while True:
            candidate = generate_tracking_number()
            if not Shipment.objects.filter(tracking_number=candidate).exists():
                return candidate

    @staticmethod
    def quote(service_type, weight_kg):
        base, per_kg, days = PRICING[service_type]
        charge = (base + per_kg * Decimal(weight_kg)).quantize(Decimal("0.01"))
        return charge, timezone.localdate() + timedelta(days=days)

    @property
    def stage_index(self):
        return STATUS_FLOW.index(self.status)

    @property
    def next_status(self):
        index = self.stage_index
        return STATUS_FLOW[index + 1] if index + 1 < len(STATUS_FLOW) else None


class ShipmentItem(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    weight_kg = models.DecimalField(
        max_digits=7, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        db_table = "shipment_items"

    def __str__(self):
        return f"{self.quantity} x {self.description}"


class StatusUpdate(models.Model):
    """One row per stage a shipment reaches; drives the tracking timeline."""

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="history")
    status = models.CharField(max_length=20, choices=Status.choices)
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="+")
    note = models.CharField(max_length=255, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "status_history"
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["shipment", "status"], name="unique_status_per_shipment"),
        ]

    def __str__(self):
        return f"{self.shipment_id}: {self.status}"
