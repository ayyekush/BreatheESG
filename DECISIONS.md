# Architecture decisions

## 1. Single PostgreSQL database with tenant FK

**Decision:** One database; `Organization` is the tenant; all business tables include `tenant_id` via FK.

**Why:** Matches assignment multi-tenancy requirement with minimal ops overhead for a 4-day prototype. Row-level security policies are documented as a production follow-up in `TRADEOFFS.md`.

## 2. Session authentication (not JWT)

**Decision:** Django session cooki es + CSRF for the React SPA.

**Why:** Faster to implement securely for a same-site or proxied dev setup; avoids token refresh UX for analysts. Render deployment sets `CORS_ALLOWED_ORIGINS` and `SESSION_COOKIE_SECURE`.

## 3. Parser-per-source-type with shared normalization utilities

**Decision:** `SapFuelParser`, `UtilityElectricityParser`, `TravelExpenseParser` behind a registry; shared date/decimal/unit helpers.

**Why:** Each export has different column semantics (German SAP headers vs English utility columns). Shared helpers keep date formats (`DD.MM.YYYY`) and European decimals consistent.

## 4. Raw + normalized dual storage

**Decision:** Every parsed row keeps `RawRecord.raw_data` and a linked `ActivityRecord`.

**Why:** Analysts must defend audit trails—compare source file values to normalized scope/category before approval.

## 5. Rule-based suspicious queue (not ML)

**Decision:** Transparent heuristics (missing plant, quantity bands, period gap, parse failure).

**Why:** Explainable flags for non-engineer users; fits intern scope without training data.

## 6. Scope mapping at parse time

| Source | Default scope | Rationale |
|--------|---------------|-----------|
| SAP fuel | Scope 1 | Stationary/mobile combustion at owned facilities |
| Utility electricity | Scope 2 | Purchased energy (location-based in full product) |
| Travel | Scope 3 | Business travel (category 6) |

Emission factors and market-based Scope 2 are out of scope—see `TRADEOFFS.md`.
