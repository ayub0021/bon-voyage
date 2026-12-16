from django.urls import path

from trips.views import (
    analyze_trip_view,
    health_check,
    list_trips_view,
    trip_detail_view,
)

urlpatterns = [
    path("health/", health_check, name="api-health"),
    path("trips/analyze/", analyze_trip_view, name="trip-analyze"),
    path("trips/", list_trips_view, name="trip-list"),
    path("trips/<int:trip_id>/", trip_detail_view, name="trip-detail"),
]
