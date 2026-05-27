from django.contrib.auth.models import User
from rest_framework import serializers

from core.models import (
    ActivityRecord,
    AnalystAction,
    AuditEvent,
    DataSource,
    IngestionRun,
    Organization,
    RawRecord,
    TenantProfile,
)


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    organization = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "organization"]

    def get_role(self, obj):
        profile = TenantProfile.objects.filter(user=obj).first()
        return profile.role if profile else None

    def get_organization(self, obj):
        profile = TenantProfile.objects.filter(user=obj).select_related("organization").first()
        return profile.organization.name if profile else None


class DataSourceSerializer(serializers.ModelSerializer):
    source_type_label = serializers.CharField(source="get_source_type_display", read_only=True)

    class Meta:
        model = DataSource
        fields = ["id", "name", "source_type", "source_type_label", "is_active", "created_at"]


class IngestionRunSerializer(serializers.ModelSerializer):
    data_source_name = serializers.CharField(source="data_source.name", read_only=True)
    source_type = serializers.CharField(source="data_source.source_type", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = IngestionRun
        fields = [
            "id",
            "data_source",
            "data_source_name",
            "source_type",
            "original_filename",
            "status",
            "status_label",
            "row_count",
            "success_count",
            "failed_count",
            "suspicious_count",
            "error_summary",
            "started_at",
            "finished_at",
        ]


class RawRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = RawRecord
        fields = ["id", "row_number", "raw_payload", "parse_status", "parse_errors"]


class ActivityRecordSerializer(serializers.ModelSerializer):
    scope_label = serializers.CharField(source="get_scope_display", read_only=True)
    review_status_label = serializers.CharField(source="get_review_status_display", read_only=True)
    source_type_label = serializers.SerializerMethodField()
    raw_record = RawRecordSerializer(read_only=True)

    class Meta:
        model = ActivityRecord
        fields = [
            "id",
            "ingestion_run",
            "data_source",
            "quantity",
            "unit",
            "period_start",
            "period_end",
            "scope",
            "scope_label",
            "category",
            "facility",
            "plant",
            "source_type",
            "source_type_label",
            "description",
            "external_reference",
            "review_status",
            "review_status_label",
            "is_suspicious",
            "suspicion_reasons",
            "raw_record",
            "created_at",
            "updated_at",
        ]

    def get_source_type_label(self, obj):
        return dict(DataSource.SourceType.choices).get(obj.source_type, obj.source_type)


class ActivityUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityRecord
        fields = [
            "quantity",
            "unit",
            "period_start",
            "period_end",
            "scope",
            "category",
            "facility",
            "plant",
            "description",
        ]


class AnalystActionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = AnalystAction
        fields = ["id", "action_type", "note", "field_changes", "username", "created_at"]


class AuditEventSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, allow_null=True)

    class Meta:
        model = AuditEvent
        fields = ["id", "entity_type", "entity_id", "event_type", "username", "payload", "created_at"]


class DashboardStatsSerializer(serializers.Serializer):
    pending_review = serializers.IntegerField()
    failed_parse = serializers.IntegerField()
    suspicious = serializers.IntegerField()
    locked = serializers.IntegerField()
    ingestion_runs = IngestionRunSerializer(many=True)
