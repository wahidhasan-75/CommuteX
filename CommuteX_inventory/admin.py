from django.contrib import admin
from .models import Service

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("service_id", "route_name", "service_type", "start_location", "end_location", "cost")
    search_fields = ("route_name", "start_location", "end_location", "service_type")
    list_filter = ("service_type",)
