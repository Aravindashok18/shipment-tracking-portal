from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from branches.models import Branch
from branches.serializers import BranchBriefSerializer

from .models import STATUS_FLOW, Shipment, ShipmentItem, Status, StatusUpdate


class ShipmentItemSerializer(serializers.ModelSerializer):
    weight_kg = serializers.DecimalField(max_digits=7, decimal_places=2, min_value=Decimal("0.01"))
    quantity = serializers.IntegerField(min_value=1, max_value=1000)

    class Meta:
        model = ShipmentItem
        fields = ["id", "description", "quantity", "weight_kg"]
        read_only_fields = ["id"]


class StatusUpdateSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    branch = BranchBriefSerializer(read_only=True)
    updated_by = serializers.SerializerMethodField()

    class Meta:
        model = StatusUpdate
        fields = ["id", "status", "status_label", "branch", "note", "updated_by", "created_at"]

    def get_updated_by(self, obj):
        if obj.updated_by is None:
            return None
        return obj.updated_by.get_full_name() or obj.updated_by.email


class ShipmentListSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    stage = serializers.IntegerField(source="stage_index", read_only=True)
    origin_branch = BranchBriefSerializer(read_only=True)
    destination_branch = BranchBriefSerializer(read_only=True)
    customer_name = serializers.SerializerMethodField()
    last_update = serializers.SerializerMethodField()
    item_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "tracking_number",
            "status",
            "status_label",
            "stage",
            "service_type",
            "origin_branch",
            "destination_branch",
            "receiver_name",
            "customer_name",
            "item_count",
            "charge",
            "expected_delivery",
            "last_update",
            "created_at",
        ]

    def get_customer_name(self, obj):
        return obj.customer.get_full_name() or obj.customer.email

    def get_last_update(self, obj):
        # Uses the prefetched history list, so no extra query per row.
        history = list(obj.history.all())
        return StatusUpdateSerializer(history[-1]).data if history else None


class ShipmentDetailSerializer(ShipmentListSerializer):
    items = ShipmentItemSerializer(many=True, read_only=True)
    history = StatusUpdateSerializer(many=True, read_only=True)
    next_status = serializers.CharField(read_only=True)
    stages = serializers.SerializerMethodField()

    class Meta(ShipmentListSerializer.Meta):
        fields = ShipmentListSerializer.Meta.fields + [
            "sender_name",
            "sender_phone",
            "sender_address",
            "receiver_phone",
            "receiver_address",
            "total_weight_kg",
            "items",
            "history",
            "next_status",
            "stages",
            "updated_at",
        ]

    def get_stages(self, obj):
        return [{"value": value, "label": Status(value).label} for value in STATUS_FLOW]


class ShipmentCreateSerializer(serializers.ModelSerializer):
    origin_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    destination_branch = serializers.PrimaryKeyRelatedField(queryset=Branch.objects.filter(is_active=True))
    items = ShipmentItemSerializer(many=True)

    class Meta:
        model = Shipment
        fields = [
            "origin_branch",
            "destination_branch",
            "sender_name",
            "sender_phone",
            "sender_address",
            "receiver_name",
            "receiver_phone",
            "receiver_address",
            "service_type",
            "items",
        ]

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Add at least one item.")
        if len(items) > 20:
            raise serializers.ValidationError("A shipment can have at most 20 items.")
        return items

    def validate(self, attrs):
        if attrs["origin_branch"] == attrs["destination_branch"]:
            raise serializers.ValidationError({"destination_branch": "Destination must differ from origin."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items")
        weight = sum(item["weight_kg"] * item["quantity"] for item in items)
        charge, expected = Shipment.quote(validated_data.get("service_type", "STANDARD"), weight)

        shipment = Shipment.objects.create(
            customer=self.context["request"].user,
            total_weight_kg=weight,
            charge=charge,
            expected_delivery=expected,
            **validated_data,
        )
        ShipmentItem.objects.bulk_create([ShipmentItem(shipment=shipment, **item) for item in items])
        StatusUpdate.objects.create(
            shipment=shipment,
            status=Status.BOOKED,
            branch=shipment.origin_branch,
            note="Shipment booked online",
            updated_by=self.context["request"].user,
        )
        return shipment


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Status.choices)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class PublicTrackingSerializer(serializers.ModelSerializer):
    """What anyone with a tracking number can see: no names, phones or addresses."""

    status_label = serializers.CharField(source="get_status_display", read_only=True)
    stage = serializers.IntegerField(source="stage_index", read_only=True)
    origin_city = serializers.CharField(source="origin_branch.city")
    destination_city = serializers.CharField(source="destination_branch.city")
    history = serializers.SerializerMethodField()
    stages = serializers.SerializerMethodField()

    class Meta:
        model = Shipment
        fields = [
            "tracking_number",
            "status",
            "status_label",
            "stage",
            "service_type",
            "origin_city",
            "destination_city",
            "expected_delivery",
            "history",
            "stages",
            "updated_at",
        ]

    def get_history(self, obj):
        return [
            {
                "status": update.status,
                "status_label": update.get_status_display(),
                "location": f"{update.branch.name}, {update.branch.city}",
                "created_at": update.created_at,
            }
            for update in obj.history.all()
        ]

    def get_stages(self, obj):
        return [{"value": value, "label": Status(value).label} for value in STATUS_FLOW]
