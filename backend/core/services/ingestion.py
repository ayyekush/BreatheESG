from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from core.models import ActivityRecord, AuditEvent, DataSource, IngestionRun, RawRecord
from core.parsers import get_parser_for_source
from core.rules import apply_suspicious_flags


def process_upload(
    *,
    tenant,
    data_source: DataSource,
    file_name: str,
    content: bytes,
    user,
) -> IngestionRun:
    run = IngestionRun.objects.create(
        tenant=tenant,
        data_source=data_source,
        status=IngestionRun.STATUS_PROCESSING,
        file_name=file_name,
        uploaded_by=user,
    )
    AuditEvent.objects.create(
        tenant=tenant,
        ingestion_run=run,
        user=user,
        action=AuditEvent.ACTION_UPLOAD,
        notes=f"Uploaded {file_name}",
        after_state={"file_name": file_name},
    )

    parser = get_parser_for_source(data_source.source_type)
    parsed_rows = parser.parse_file(content)
    run.row_count = len(parsed_rows)

    success = 0
    failed = 0
    errors_summary: list[str] = []

    with transaction.atomic():
        for idx, prow in enumerate(parsed_rows, start=1):
            parse_status = RawRecord.PARSE_OK if prow.ok else RawRecord.PARSE_FAILED
            if not prow.ok:
                failed += 1
                if len(errors_summary) < 5:
                    errors_summary.append(f"Row {idx}: {'; '.join(prow.errors)}")
            else:
                success += 1

            raw = RawRecord.objects.create(
                tenant=tenant,
                ingestion_run=run,
                row_number=idx,
                raw_data=prow.raw,
                parse_status=parse_status,
                parse_errors=prow.errors,
            )

            activity = ActivityRecord(
                tenant=tenant,
                ingestion_run=run,
                raw_record=raw,
                quantity=prow.quantity,
                unit=prow.unit,
                period_start=prow.period_start,
                period_end=prow.period_end,
                scope=prow.scope,
                category=prow.category,
                facility_plant=prow.facility_plant,
                source_type=data_source.source_type,
                description=prow.description,
                normalized_extra=prow.extra,
                review_status=(
                    ActivityRecord.REVIEW_PENDING
                    if prow.ok
                    else ActivityRecord.REVIEW_REJECTED
                ),
            )
            apply_suspicious_flags(activity)
            if not prow.ok:
                activity.suspicious_flags = list(
                    set(activity.suspicious_flags + ["parse_failure"])
                )
                activity.is_suspicious = True
            activity.save()

        run.success_count = success
        run.failed_count = failed
        if failed == run.row_count and run.row_count > 0:
            run.status = IngestionRun.STATUS_FAILED
        elif failed > 0:
            run.status = IngestionRun.STATUS_PARTIAL
        else:
            run.status = IngestionRun.STATUS_COMPLETED
        run.error_summary = "\n".join(errors_summary)
        run.completed_at = timezone.now()
        run.save()

    return run
