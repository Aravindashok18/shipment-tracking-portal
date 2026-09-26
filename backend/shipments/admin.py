from django.contrib import admin

from .models import Shipment, ShipmentItem, StatusUpdate


class ShipmentItemInline(admin.TabularInline):
    model = ShipmentItem
    extra = 0


class StatusUpdateInline(admin.TabularInline):
    model = StatusUpdate
    extra = 0
    readonly_fields = ("status", "branch", "note", "updated_by", "created_at")


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ("tracking_number", "customer", "origin_branch", "destination_branch", "status", "created_at")
    list_filter = ("status", "service_type", "origin_branch", "destination_branch")
    search_fields = ("tracking_number", "receiver_name", "customer__email")
    list_select_related = ("customer", "origin_branch", "destination_branch")
    inlines = [ShipmentItemInline, StatusUpdateInline]
