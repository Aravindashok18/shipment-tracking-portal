from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsCustomer, IsStaffOrAdmin

from . import services
from .models import Shipment
from .serializers import (
    PublicTrackingSerializer,
    ShipmentCreateSerializer,
    ShipmentDetailSerializer,
    ShipmentListSerializer,
    StatusChangeSerializer,
)


class ShipmentListCreateView(generics.ListCreateAPIView):
    """GET lists shipments visible to the caller; POST books a new one (customers)."""

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsCustomer()]
        return super().get_permissions()

    def get_serializer_class(self):
        return ShipmentCreateSerializer if self.request.method == "POST" else ShipmentListSerializer

    def get_queryset(self):
        queryset = services.with_list_relations(services.visible_shipments(self.request.user))
        params = self.request.query_params
        if params.get("status"):
            queryset = queryset.filter(status=params["status"].upper())
        if params.get("search"):
            term = params["search"].strip()
            queryset = queryset.filter(Q(tracking_number__icontains=term) | Q(receiver_name__icontains=term))
        if params.get("direction") == "incoming" and self.request.user.branch_id:
            queryset = queryset.filter(destination_branch_id=self.request.user.branch_id)
        elif params.get("direction") == "outgoing" and self.request.user.branch_id:
            queryset = queryset.filter(origin_branch_id=self.request.user.branch_id)
        return queryset.annotate(item_count=Count("items")).order_by("-created_at")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        shipment = serializer.save()
        detail = self._detail(shipment.pk)
        return Response(ShipmentDetailSerializer(detail).data, status=status.HTTP_201_CREATED)

    def _detail(self, pk):
        return services.with_list_relations(Shipment.objects.all()).prefetch_related("items").get(pk=pk)


class ShipmentDetailView(generics.RetrieveAPIView):
    serializer_class = ShipmentDetailSerializer

    def get_queryset(self):
        return services.with_list_relations(services.visible_shipments(self.request.user)).prefetch_related("items")


class ShipmentStatusView(APIView):
    """Advance a shipment to its next stage (branch staff / admin)."""

    permission_classes = [IsStaffOrAdmin]

    def post(self, request, pk):
        shipment = get_object_or_404(
            services.visible_shipments(request.user).select_related("origin_branch", "destination_branch"), pk=pk
        )
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.advance_status(
            shipment, serializer.validated_data["status"], request.user, serializer.validated_data["note"]
        )

        updated = services.with_list_relations(Shipment.objects.all()).prefetch_related("items").get(pk=pk)
        return Response(ShipmentDetailSerializer(updated).data)


class TrackShipmentView(generics.RetrieveAPIView):
    """Public tracking page lookup by tracking number."""

    serializer_class = PublicTrackingSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "tracking"
    lookup_field = "tracking_number"

    def get_object(self):
        queryset = Shipment.objects.select_related("origin_branch", "destination_branch").prefetch_related(
            services.history_prefetch()
        )
        return get_object_or_404(queryset, tracking_number=self.kwargs["tracking_number"].strip().upper())


class DashboardView(APIView):
    """Stage counts plus the ten most recent shipments for the signed-in user.

    Runs a fixed 4 queries however many shipments are returned: the auth user,
    one aggregate for the counts, the shipments with their customer and
    branches joined in, and one prefetch for the status history.
    """

    def get(self, request):
        visible = services.visible_shipments(request.user)
        counts = services.status_counts(visible)
        recent = services.recent_shipments(visible)
        return Response(
            {
                "counts": counts,
                "recent": ShipmentListSerializer(recent, many=True).data,
            }
        )
