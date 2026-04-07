# ARIA v2 Technician Setup Guide

Use this guide on the organization (air-gapped) machine.

## 1) Place required files in project folder

1. Copy project folder to target machine.
2. Place organization knowledge base Excel at:
   - `backend/data/knowledge_base/rig_fault_logs.xlsx`
3. Ensure offline artifacts (if provided) are present:
   - `artifacts/offline/docker-images/*.tar`

## 2) Verify local prerequisites

- Docker Desktop installed and running
- Ollama running on host
- `llama3` model available in Ollama

## 3) Run one-command technician setup

From project root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase5_technician_setup.ps1
```

What it does:
- verifies KB Excel exists
- creates `docker/.env` from template if missing
- runs preflight checks (Docker + Ollama + model)
- loads offline Docker images (if archives exist)
- starts stack and runs DB migrations
- verifies health and prints service status

## 4) Access application

- Frontend: `http://localhost:3000`
- Backend health: `http://localhost:8000/health`

## 5) Day-2 operations

Status:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_status.ps1
```

Stop:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_stop.ps1
```

Start again:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_setup_and_start.ps1
```

## Troubleshooting quick notes

- If preflight says model missing:
  - ensure Ollama has `llama3` family model loaded on host.
- If image archives are missing:
  - either copy `artifacts/offline/docker-images` or pre-load images manually.
- If KB file missing:
  - setup script will stop and print exact required path.
