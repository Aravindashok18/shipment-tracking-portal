from django.urls import path

from . import views

urlpatterns = [
    path("shipments/", views.ShipmentListCreateView.as_view(), name="shipment-list"),
    path("shipments/<int:pk>/", views.ShipmentDetailView.as_view(), name="shipment-detail"),
    path("shipments/<int:pk>/status/", views.ShipmentStatusView.as_view(), name="shipment-status"),
    path("track/<str:tracking_number>/", views.TrackShipmentView.as_view(), name="track"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
]
