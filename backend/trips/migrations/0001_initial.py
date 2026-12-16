from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="TripAnalysis",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("origin", models.CharField(max_length=255)),
                ("destination", models.CharField(max_length=255)),
                ("origin_resolved", models.JSONField(default=dict)),
                ("destination_resolved", models.JSONField(default=dict)),
                ("departure_date", models.DateField()),
                ("departure_time", models.TimeField()),
                ("truck_weight_lbs", models.FloatField()),
                ("checkpoint_interval_miles", models.PositiveIntegerField()),
                (
                    "recommended_route_id",
                    models.CharField(blank=True, max_length=64, null=True),
                ),
                ("no_safe_route", models.BooleanField(default=False)),
                ("recommendation_explanation", models.TextField(blank=True)),
                ("routing_notice", models.TextField(blank=True, null=True)),
                ("analysis_payload", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]
