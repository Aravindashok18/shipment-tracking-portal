from django.db import transaction
from django.db.models import Count, Prefetch, Q
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import STATUS_FLOW, Shipment, Status, StatusUpdate

# Stages recorded by the branch the parcel leaves from vs. the branch it arrives at.
ORIGIN_STAGES = {Status.PICKED_UP, Status.IN_TRANSIT}
DESTINATION_STAGES = {Status.AT_DESTINATION, Status.OUT_FOR_DELIVERY, Status.DELIVERED}


def visible_shipments(user):
    """Shipments a user is allowed to see, based on their role."""
    queryset = Shipment.objects.all()
    if user.is_admin:
        return queryset
    if user.is_branch_staff:
        if user.branch_id is None:
            return queryset.none()
        return queryset.filter(Q(origin_branch_id=user.branch_id) | Q(destination_branch_id=user.branch_id))
    return queryset.filter(customer=user)


def history_prefetch():
    return Prefetch("history", queryset=StatusUpdate.objects.select_related("branch", "updated_by"))


def with_list_relations(queryset):
    """Everything the list/dashboard serializers touch, loaded in 2 extra queries at most."""
    return queryset.select_related("customer", "origin_branch", "destination_branch").prefetch_related(
        history_prefetch()
    )


def status_counts(queryset):
    """Totals per stage in a single aggregate query."""
    aggregates = {"total": Count("id")}
    for value in STATUS_FLOW:
        aggregates[value] = Count("id", filter=Q(status=value))
    return queryset.aggregate(**aggregates)


def recent_shipments(queryset, limit=10):
    return with_list_relations(queryset).annotate(item_count=Count("items")).order_by("-created_at")[:limit]


def responsible_branch(shipment, new_status):
    return shipment.origin_branch if new_status in ORIGIN_STAGES else shipment.destination_branch


def advance_status(shipment, new_status, user, note=""):
    """Move a shipment to its next stage and log it.

    Stages can't be skipped or reversed, and branch staff can only record the
    stages that happen at their own branch.
    """
    if shipment.status == Status.DELIVERED:
        raise ValidationError({"status": "This shipment has already been delivered."})

    expected = shipment.next_status
    if new_status != expected:
        raise ValidationError(
            {"status": f"Next stage must be '{Status(expected).label}', not '{Status(new_status).label}'."}
        )

    branch = responsible_branch(shipment, new_status)
    if not user.is_admin and user.branch_id != branch.id:
        raise PermissionDenied(f"Only staff at {branch.name} can mark this shipment as '{Status(new_status).label}'.")

    with transaction.atomic():
        # Lock the row so two staff members can't record the same stage at once.
        locked = Shipment.objects.select_for_update().get(pk=shipment.pk)
        if locked.status != shipment.status:
            raise ValidationError({"status": "This shipment was just updated by someone else. Refresh and try again."})
        locked.status = new_status
        locked.save(update_fields=["status", "updated_at"])
        StatusUpdate.objects.create(shipment=locked, status=new_status, branch=branch, note=note, updated_by=user)
    return locked
