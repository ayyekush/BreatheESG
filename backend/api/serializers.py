from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers

from core.models import (
    ActivityRecord,
    AuditEvent,
    DataSource,
    IngestionRun,
    RawRecord,
)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role", read_only=True)
    tenant = serializers.CharField(source="profile.tenant.name", read_only=True)
    tenant_slug = serializers.CharField(source="profile.tenant.slug", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "role", "tenant", "tenant_slug"]


class DataSourceSerializer(serializers.ModelSerializer):
    source_type_label = serializers.CharField(source="get_source_type_display", read_only=True)

    class Meta:
        model = DataSource
        fields = [
            "id",
            "source_type",
            "source_type_label",
            "name",
            "description",
            "is_active",
        ]


class IngestionRunSerializer(serializers.ModelSerializer):
    data_source_label = serializers.CharField(
        source="data_source.get_source_type_display",
        read_only=True,
    )
    source_type = serializers.CharField(source="data_source.source_type", read_only=True)

    class Meta:
        model = IngestionRun
        fields = [
            "id",
            "data_source",
            "source_type",
            "data_source_label",
            "status",
            "file_name",
            "row_count",
            "success_count",
            "failed_count",
            "error_summary",
            "created_at",
            "completed_at",
        ]


class RawRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = RawRecord
        fields = ["id", "row_number", "raw_data", "parse_status", "parse_errors"]


class AuditEventSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="")

    class Meta:
        model = AuditEvent
        fields = ["id", "action", "notes", "username", "before_state", "after_state", "created_at"]


class ActivityRecordSerializer(serializers.ModelSerializer):
    raw = RawRecordSerializer(source="raw_record", read_only=True)
    scope_label = serializers.CharField(source="get_scope_display", read_only=True)
    review_status_label = serializers.CharField(
        source="get_review_status_display",
        read_only=True,
    )
    suspicious_flag_labels = serializers.SerializerMethodField()

    class Meta:
        model = ActivityRecord
        fields = [
            "id",
            "ingestion_run",
            "quantity",
            "unit",
            "period_start",
            "period_end",
            "scope",
            "scope_label",
            "category",
            "facility_plant",
            "source_type",
            "description",
            "review_status",
            "review_status_label",
            "suspicious_flags",
            "suspicious_flag_labels",
            "is_suspicious",
            "normalized_extra",
            "raw",
            "created_at",
            "updated_at",
        ]

    def get_suspicious_flag_labels(self, obj):
        labels = {
            "missing_plant": "Missing plant / site",
            "unit_outlier": "Quantity outside expected range",
            "period_gap": "Billing period longer than 95 days",
            "period_invalid": "Period end before start",
            "missing_period": "Missing reporting period",
            "parse_failure": "Could not parse source row",
            "unknown_unit": "Unrecognized unit of measure",
        }
        return [labels.get(f, f.replace("_", " ").title()) for f in obj.suspicious_flags]


class ActivityReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["approve", "reject", "lock", "unlock"])
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class DashboardStatsSerializer(serializers.Serializer):
    pending_count = serializers.IntegerField()
    failed_count = serializers.IntegerField()
    suspicious_count = serializers.IntegerField()
    approved_count = serializers.IntegerField()
    runs_by_source = serializers.DictField()
