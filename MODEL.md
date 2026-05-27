# Data model

Multi-tenant ESG activity ingestion and analyst review. Every tenant-scoped table carries `tenant_id` via FK to `Organization`.

## Entity relationship (logical)

```mermaid
erDiagram
    Organization ||--o{ UserProfile : has
    Organization ||--o{ DataSource : configures
    Organization ||--o{ IngestionRun : owns
    DataSource ||--o{ IngestionRun : receives
    IngestionRun ||--o{ RawRecord : contains
    IngestionRun ||--o{ ActivityRecord : produces
    RawRecord ||--o| ActivityRecord : normalizes_to
    ActivityRecord ||--o{ AuditEvent : audited_by
    User ||--o| UserProfile : belongs_to
```

## Organization (tenant)

| Field | Type | Notes |
|-------|------|-------|
| `name` | string | Display name |
| `slug` | slug | Unique tenant key |

## UserProfile

Links Django `User` to exactly one `Organization` with role `analyst` or `admin`. Admins can lock records for audit.

## DataSource

Per-tenant connector definition.

| `source_type` | Scope default | Parser |
|---------------|---------------|--------|
| `sap_fuel` | Scope 1 | German/English SAP flat export |
| `utility_electricity` | Scope 2 | Utility portal CSV |
| `travel_expense` | Scope 3 | Concur-like travel CSV |

Unique on `(tenant, source_type)`.

## IngestionRun

One uploaded file execution.

- **Status:** `pending` → `processing` → `completed` | `partial` | `failed`
- Counters: `row_count`, `success_count`, `failed_count`
- `error_summary`: first parse errors (cap 5 lines)

## RawRecord

Immutable source row snapshot.

| Field | Purpose |
|-------|---------|
| `row_number` | 1-based CSV row |
| `raw_data` | JSON dict of column → value |
| `parse_status` | `ok` / `failed` |
| `parse_errors` | string list |

## ActivityRecord (normalized)

Canonical row for GHG reporting prep (not full emission factors in this prototype).

| Field | Description |
|-------|-------------|
| `quantity`, `unit` | Normalized amount (comma decimals, unit aliases) |
| `period_start`, `period_end` | Activity period |
| `scope` | `1`, `2`, or `3` |
| `category` | e.g. `purchased_electricity`, `business_travel_flight` |
| `facility_plant` | Plant code, site, or cost center |
| `source_type` | Denormalized from data source |
| `review_status` | `pending`, `approved`, `rejected`, `locked` |
| `suspicious_flags` | Rule codes (see below) |
| `is_suspicious` | Indexed boolean for queues |
| `normalized_extra` | Source-specific fields (vendor, document, cost) |

### Suspicious rules (`core/rules.py`)

| Flag | Trigger |
|------|---------|
| `missing_plant` | Empty / unknown facility |
| `unit_outlier` | Quantity outside demo band for unit |
| `period_gap` | Period > 95 days |
| `period_invalid` | End before start |
| `missing_period` | No dates |
| `parse_failure` | Parser errors on raw row |
| `unknown_unit` | Unit not in band table |

## AuditEvent

Append-only analyst actions: `upload`, `approve`, `reject`, `edit`, `lock`, `unlock` with optional `before_state` / `after_state` JSON snapshots.

## Review workflow

1. Upload CSV → `IngestionRun` + `RawRecord` + `ActivityRecord` (pending or rejected if parse failed).
2. Analyst reviews **pending** (non-suspicious) and **needs attention** (suspicious) queues.
3. **Approve** → `approved`; **Reject** → `rejected`; **Lock** (admin) → immutable `locked`.
4. All actions write `AuditEvent`.
