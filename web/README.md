# MediMetrics DW — Results & Analytics Portal

Static React + Vite + TypeScript website publishing all outputs across the **Batch**, **Distributed**, and **Real-Time** Medicare Data Warehouse implementations.

## Rebuild Data from Source Files
```bash
python3 scripts/prepare_site_data.py
```
This discovers all files in `../EDA final Project` and `../EDA PROJECT`, validates key metrics with build-time assertions, copies PNG/PDF/DOCX/PBIX assets into `public/assets/`, and writes `src/data/*.json` + `scripts/build_report.md`.

## Development & Production Build
```bash
npm install
npm run dev      # Local dev server
npm run build    # Outputs static offline-ready bundle to dist/
npm run preview  # Preview dist/ locally
```
