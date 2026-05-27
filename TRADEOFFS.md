# Intentional tradeoffs (4-day scope)

## 1. No emission factor engine

**Limit:** We normalize activity data (quantity, unit, period, scope, category) but do **not** compute tCO₂e.

**Why:** Factor libraries (DEFRA, EPA, supplier-specific) need versioning, GWP choice, and audit—separate team-sized effort. Production would add `EmissionFactor` + calculation jobs post-approval.

## 2. Single demo tenant in seed data

**Limit:** `load_demo_data` creates one organization (`demo-manufacturing`). Upload APIs enforce tenant via `UserProfile` but there is no self-service tenant signup UI.

**Why:** Assignment focuses on ingestion/review, not SaaS onboarding. Multi-tenant isolation is modeled in schema for extension.

## 3. Suspicious rules use static quantity bands

**Limit:** Outlier detection uses fixed min/max per unit, not per-facility historical baselines.

**Why:** Baselines need 12+ months of approved data. Static bands still demonstrate queue routing with sample outliers (e.g. 999,999 L row).
