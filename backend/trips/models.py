from django.db import models


class TripAnalysis(models.Model):
    origin = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    origin_resolved = models.JSONField(default=dict)
    destination_resolved = models.JSONField(default=dict)
    departure_date = models.DateField()
    departure_time = models.TimeField()
    truck_weight_lbs = models.FloatField()
    checkpoint_interval_miles = models.PositiveIntegerField()

    recommended_route_id = models.CharField(max_length=64, null=True, blank=True)
    no_safe_route = models.BooleanField(default=False)
    recommendation_explanation = models.TextField(blank=True)
    routing_notice = models.TextField(null=True, blank=True)

    analysis_payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.origin} -> {self.destination} ({self.departure_date} {self.departure_time})"
