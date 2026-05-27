# Data source research

## SAP fuel & procurement (flat CSV)

**Typical origin:** SAP MM/FI exports or Fiori “Export to Spreadsheet” on material documents / purchase history—not a single standard API for all customers.

**Column patterns we support (German + English):**

| Canonical | Aliases |
|-----------|---------|
| Plant | `Werk`, `Plant`, `Facility` |
| Quantity | `Menge`, `Quantity` |
| Unit | `Einheit`, `Unit` |
| Posting date | `Buchungsdatum`, `Posting Date` |
| Material | `Material`, `Materialnummer` |
| Vendor | `Lieferant`, `Vendor` |

**References:**

- SAP Help — [Material Documents](https://help.sap.com/docs/SAP_ERP_LOGISTICS_MATERIALS_MANAGEMENT) (export varies by transaction)
- GHG Protocol — [Scope 1: Direct emissions](https://ghgprotocol.org/scope-1-guidance)

**Sample:** `samples/sap_fuel_procurement.csv` uses German headers and intentional bad rows.

## Utility electricity portal CSV

**Typical origin:** Utility customer portals (e.g. consolidated billing exports) with meter ID, billing period, and kWh usage.

**Column patterns:**

| Canonical | Aliases |
|-----------|---------|
| Site | `Site`, `Meter ID`, `Service Address` |
| Usage | `kWh`, `Usage (kWh)`, `Consumption` |
| Period | `Period Start` / `Period End`, `From` / `To` |

**References:**

- EPA — [Scope 2 Guidance](https://www.epa.gov/climateleadership/scope-2-guidance)
- Common utility Green Button / CSV layouts (vendor-specific; we accept flexible headers)

**Sample:** `samples/utility_electricity.csv` includes a 5-month period gap row.

## Corporate travel (Concur-style)

**Typical origin:** SAP Concur, Navan, or finance AP exports with trip date, mode, distance, and cost center.

**Column patterns:**

| Canonical | Aliases |
|-----------|---------|
| Trip date | `Trip Date`, `Expense Date` |
| Distance | `Distance`, `Miles`, `Km` |
| Mode | `Mode`, `Transport Type` |
| Department | `Department`, `Cost Center` |

**References:**

- GHG Protocol — [Scope 3: Business travel](https://ghgprotocol.org/scope-3-technical-calculation-guidance)
- Concur expense export field names vary by template; alias map handles common variants

**Sample:** `samples/corporate_travel.csv` — missing date and extreme distance for queue testing.
