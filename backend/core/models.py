from django.conf import settings
from django.db import models


class Organization(models.Model):
    """Tenant boundary for multi-tenant ESG data."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="users",
    )
    role = models.CharField(
        max_length=32,
        choices=[
            ("analyst", "Analyst"),
            ("admin", "Admin"),
        ],
        default="analyst",
    )

    def __str__(self):
        return f"{self.user.username} @ {self.tenant.slug}"


class DataSource(models.Model):
    SOURCE_SAP_FUEL = "sap_fuel"
    SOURCE_UTILITY = "utility_electricity"
    SOURCE_TRAVEL = "travel_expense"

    SOURCE_CHOICES = [
        (SOURCE_SAP_FUEL, "SAP fuel & procurement"),
        (SOURCE_UTILITY, "Utility electricity portal"),
        (SOURCE_TRAVEL, "Corporate travel expenses"),
    ]

    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="data_sources",
    )
    source_type = models.CharField(max_length=32, choices=SOURCE_CHOICES)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("tenant", "source_type")]
        ordering = ["source_type"]

    def __str__(self):
        return f"{self.tenant.slug}: {self.get_source_type_display()}"


class IngestionRun(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"
    STATUS_PARTIAL = "partial"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
        (STATUS_PARTIAL, "Partial"),
    ]

    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="ingestion_runs",
    )
    data_source = models.ForeignKey(
        DataSource,
        on_delete=models.CASCADE,
        related_name="runs",
    )
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    file_name = models.CharField(max_length=512, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    success_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    error_summary = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Run {self.pk} ({self.data_source.source_type})"


class RawRecord(models.Model):
    PARSE_OK = "ok"
    PARSE_FAILED = "failed"
    PARSE_SKIPPED = "skipped"

    PARSE_CHOICES = [
        (PARSE_OK, "OK"),
        (PARSE_FAILED, "Failed"),
        (PARSE_SKIPPED, "Skipped"),
    ]

    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="raw_records",
    )
    ingestion_run = models.ForeignKey(
        IngestionRun,
        on_delete=models.CASCADE,
        related_name="raw_records",
    )
    row_number = models.PositiveIntegerField()
    raw_data = models.JSONField(default=dict)
    parse_status = models.CharField(
        max_length=16,
        choices=PARSE_CHOICES,
        default=PARSE_OK,
    )
    parse_errors = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["row_number"]
        unique_together = [("ingestion_run", "row_number")]


class ActivityRecord(models.Model):
    SCOPE_1 = "1"
    SCOPE_2 = "2"
    SCOPE_3 = "3"

    SCOPE_CHOICES = [
        (SCOPE_1, "Scope 1"),
        (SCOPE_2, "Scope 2"),
        (SCOPE_3, "Scope 3"),
    ]

    REVIEW_PENDING = "pending"
    REVIEW_APPROVED = "approved"
    REVIEW_REJECTED = "rejected"
    REVIEW_LOCKED = "locked"

    REVIEW_CHOICES = [
        (REVIEW_PENDING, "Pending review"),
        (REVIEW_APPROVED, "Approved"),
        (REVIEW_REJECTED, "Rejected"),
        (REVIEW_LOCKED, "Locked"),
    ]

    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="activities",
    )
    ingestion_run = models.ForeignKey(
        IngestionRun,
        on_delete=models.CASCADE,
        related_name="activities",
    )
    raw_record = models.OneToOneField(
        RawRecord,
        on_delete=models.CASCADE,
        related_name="activity",
        null=True,
        blank=True,
    )
    quantity = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    unit = models.CharField(max_length=32, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    scope = models.CharField(max_length=1, choices=SCOPE_CHOICES, blank=True)
    category = models.CharField(max_length=128, blank=True)
    facility_plant = models.CharField(max_length=128, blank=True)
    source_type = models.CharField(max_length=32, blank=True)
    description = models.CharField(max_length=512, blank=True)
    review_status = models.CharField(
        max_length=16,
        choices=REVIEW_CHOICES,
        default=REVIEW_PENDING,
    )
    suspicious_flags = models.JSONField(default=list, blank=True)
    is_suspicious = models.BooleanField(default=False)
    normalized_extra = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "review_status"]),
            models.Index(fields=["tenant", "is_suspicious"]),
        ]


class AuditEvent(models.Model):
    ACTION_UPLOAD = "upload"
    ACTION_PARSE = "parse"
    ACTION_APPROVE = "approve"
    ACTION_REJECT = "reject"
    ACTION_EDIT = "edit"
    ACTION_LOCK = "lock"
    ACTION_UNLOCK = "unlock"

    ACTION_CHOICES = [
        (ACTION_UPLOAD, "Upload"),
        (ACTION_PARSE, "Parse"),
        (ACTION_APPROVE, "Approve"),
        (ACTION_REJECT, "Reject"),
        (ACTION_EDIT, "Edit"),
        (ACTION_LOCK, "Lock"),
        (ACTION_UNLOCK, "Unlock"),
    ]

    tenant = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="audit_events",
    )
    activity = models.ForeignKey(
        ActivityRecord,
        on_delete=models.CASCADE,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    ingestion_run = models.ForeignKey(
        IngestionRun,
        on_delete=models.CASCADE,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=16, choices=ACTION_CHOICES)
    notes = models.TextField(blank=True)
    before_state = models.JSONField(default=dict, blank=True)
    after_state = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
