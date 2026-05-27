# Generated manually for breathe-esg-prototype

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255)),
                ("slug", models.SlugField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("analyst", "Analyst"), ("admin", "Admin")], default="analyst", max_length=32)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="users", to="core.organization")),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="profile", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="DataSource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("source_type", models.CharField(choices=[("sap_fuel", "SAP fuel & procurement"), ("utility_electricity", "Utility electricity portal"), ("travel_expense", "Corporate travel expenses")], max_length=32)),
                ("name", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="data_sources", to="core.organization")),
            ],
            options={"ordering": ["source_type"], "unique_together": {("tenant", "source_type")}},
        ),
        migrations.CreateModel(
            name="IngestionRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("pending", "Pending"), ("processing", "Processing"), ("completed", "Completed"), ("failed", "Failed"), ("partial", "Partial")], default="pending", max_length=16)),
                ("file_name", models.CharField(blank=True, max_length=512)),
                ("row_count", models.PositiveIntegerField(default=0)),
                ("success_count", models.PositiveIntegerField(default=0)),
                ("failed_count", models.PositiveIntegerField(default=0)),
                ("error_summary", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("data_source", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="runs", to="core.datasource")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="ingestion_runs", to="core.organization")),
                ("uploaded_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="RawRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("row_number", models.PositiveIntegerField()),
                ("raw_data", models.JSONField(default=dict)),
                ("parse_status", models.CharField(choices=[("ok", "OK"), ("failed", "Failed"), ("skipped", "Skipped")], default="ok", max_length=16)),
                ("parse_errors", models.JSONField(blank=True, default=list)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("ingestion_run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="raw_records", to="core.ingestionrun")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="raw_records", to="core.organization")),
            ],
            options={"ordering": ["row_number"], "unique_together": {("ingestion_run", "row_number")}},
        ),
        migrations.CreateModel(
            name="ActivityRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("quantity", models.DecimalField(blank=True, decimal_places=6, max_digits=18, null=True)),
                ("unit", models.CharField(blank=True, max_length=32)),
                ("period_start", models.DateField(blank=True, null=True)),
                ("period_end", models.DateField(blank=True, null=True)),
                ("scope", models.CharField(blank=True, choices=[("1", "Scope 1"), ("2", "Scope 2"), ("3", "Scope 3")], max_length=1)),
                ("category", models.CharField(blank=True, max_length=128)),
                ("facility_plant", models.CharField(blank=True, max_length=128)),
                ("source_type", models.CharField(blank=True, max_length=32)),
                ("description", models.CharField(blank=True, max_length=512)),
                ("review_status", models.CharField(choices=[("pending", "Pending review"), ("approved", "Approved"), ("rejected", "Rejected"), ("locked", "Locked")], default="pending", max_length=16)),
                ("suspicious_flags", models.JSONField(blank=True, default=list)),
                ("is_suspicious", models.BooleanField(default=False)),
                ("normalized_extra", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("ingestion_run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="activities", to="core.ingestionrun")),
                ("raw_record", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="activity", to="core.rawrecord")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="activities", to="core.organization")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(choices=[("upload", "Upload"), ("parse", "Parse"), ("approve", "Approve"), ("reject", "Reject"), ("edit", "Edit"), ("lock", "Lock"), ("unlock", "Unlock")], max_length=16)),
                ("notes", models.TextField(blank=True)),
                ("before_state", models.JSONField(blank=True, default=dict)),
                ("after_state", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("activity", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="audit_events", to="core.activityrecord")),
                ("ingestion_run", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="audit_events", to="core.ingestionrun")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="audit_events", to="core.organization")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="activityrecord",
            index=models.Index(fields=["tenant", "review_status"], name="core_activi_tenant__a1b2c3_idx"),
        ),
        migrations.AddIndex(
            model_name="activityrecord",
            index=models.Index(fields=["tenant", "is_suspicious"], name="core_activi_tenant__d4e5f6_idx"),
        ),
    ]
