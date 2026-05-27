# Sample CSV files

| File | Source | Intentional issues |
|------|--------|-------------------|
| `sap_fuel_procurement.csv` | SAP MM/FI flat export (German headers) | Row 3 missing `Werk`; row 4 quantity outlier; row 5 valid |
| `utility_electricity.csv` | Utility portal download | Row 3 missing site; row 4 >95-day period gap |
| `corporate_travel.csv` | Concur-style travel export | Row 4 missing date; row 5 distance outlier |

Load with: `python manage.py load_demo_data` (from `backend/`).
