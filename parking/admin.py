from django.contrib import admin
from .models import ParkingSpot, Booking


@admin.register(ParkingSpot)
class ParkingSpotAdmin(admin.ModelAdmin):
    list_display = ("number", "is_occupied")
    list_filter = ("is_occupied",)
    search_fields = ("number",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("user", "parking_spot", "start_time", "end_time")
    list_filter = ("parking_spot",)
    search_fields = ("user__username", "parking_spot__number")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
