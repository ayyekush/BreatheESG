from django.contrib import admin

from core.models import (
    ActivityRecord,
    AuditEvent,
    DataSource,
    IngestionRun,
    Organization,
    RawRecord,
    UserProfile,
)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "tenant", "role")
    list_filter = ("role", "tenant")


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "source_type", "name", "is_active")
    list_filter = ("source_type", "tenant")


@admin.register(IngestionRun)
class IngestionRunAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "data_source", "status", "row_count", "created_at")
    list_filter = ("status", "data_source__source_type")


@admin.register(RawRecord)
class RawRecordAdmin(admin.ModelAdmin):
    list_display = ("ingestion_run", "row_number", "parse_status")


@admin.register(ActivityRecord)
class ActivityRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "tenant",
        "scope",
        "quantity",
        "unit",
        "review_status",
        "is_suspicious",
    )
    list_filter = ("review_status", "scope", "is_suspicious")


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "activity", "created_at")
    list_filter = ("action",)
