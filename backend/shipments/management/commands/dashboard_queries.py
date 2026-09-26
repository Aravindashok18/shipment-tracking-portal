from django.core.management.base import BaseCommand
from django.db import connection
from django.test.utils import CaptureQueriesContext

from accounts.models import User
from shipments import services
from shipments.models import STATUS_FLOW, Shipment
from shipments.serializers import ShipmentListSerializer


class Command(BaseCommand):
    help = "Compare SQL query counts for the dashboard with and without select_related/prefetch_related."

    def handle(self, *args, **options):
        user = User.objects.filter(role=User.Role.ADMIN).first()
        if user is None or not Shipment.objects.exists():
            self.stderr.write("Run `python manage.py seed_demo` first.")
            return

        with CaptureQueriesContext(connection) as naive:
            User.objects.get(pk=user.pk)
            counts = {value: Shipment.objects.filter(status=value).count() for value in STATUS_FLOW}
            counts["total"] = Shipment.objects.count()
            for shipment in Shipment.objects.order_by("-created_at")[:10]:
                row = ShipmentListSerializer(shipment).data
                row["item_count"] = shipment.items.count()

        with CaptureQueriesContext(connection) as optimised:
            User.objects.get(pk=user.pk)
            services.status_counts(Shipment.objects.all())
            ShipmentListSerializer(services.recent_shipments(Shipment.objects.all()), many=True).data

        self.stdout.write(f"Lazy loading:                      {len(naive.captured_queries)} queries")
        self.stdout.write(f"select_related + prefetch_related: {len(optimised.captured_queries)} queries")
