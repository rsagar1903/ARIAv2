# ARIA v2 Handover and Signoff (Phase 6/7/8)

This closes delivery with a repeatable release checklist, transfer manifest, and dry-run validation report.

## 1) Handover Package Contents

Deliver to organization technician:

1. Source repository snapshot (this project)
2. Offline artifacts under `artifacts/offline/`:
   - `docker-images/`
   - `python-wheelhouse/` (if provided)
   - `frontend-dist/` (recommended)
   - `manifest/checksums.sha256.txt`
3. Technician guide:
   - `docs/TECHNICIAN_SETUP.md`

## 2) Generate Release Manifest

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase7_generate_release_manifest.ps1
```

Outputs:
- `artifacts/offline/manifest/release-manifest.json`
- `artifacts/offline/manifest/release-manifest.csv`

## 3) Run Dry-Run Validation

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase8_dry_run_validate.ps1
```

Output report:
- `docs/reports/DRY_RUN_REPORT.md`

## 4) Signoff Criteria

Approve release only if:
1. Dry-run report has no failing checks
2. Technician setup script runs successfully
3. ARIA v2 frontend opens at `http://localhost:3000`
4. Backend health returns healthy at `http://localhost:8000/health`
5. Knowledge base file is detected and ingestion path is stable

## 5) Final Release Note Template

Use this text in release note:

`ARIA v2 air-gapped package prepared with Docker-only runtime, offline startup automation, technician setup runbook, and validation report.`
