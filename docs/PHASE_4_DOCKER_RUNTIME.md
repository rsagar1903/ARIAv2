# ARIA v2 Phase 4: Docker-Only Runtime and Startup

This phase standardizes runtime for air-gapped deployment:
- PostgreSQL in Docker
- Redis in Docker
- Backend in Docker
- Frontend in Docker
- Ollama on host (model: `llama3*`)

## Compose Profile

Use:

`docker/docker-compose.offline.yml`

This profile uses prebuilt local images:
- `aria-v2-backend:latest`
- `aria-v2-frontend:latest`
- `aria-v2-postgres:latest`
- `aria-v2-redis:latest`

## Scripts

### 1) Preflight checks

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_preflight.ps1
```

Checks:
- Docker daemon + compose
- Ollama availability at `http://localhost:11434`
- presence of a model starting with `llama3`

### 2) Setup and start (recommended one-command flow)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_setup_and_start.ps1
```

Flow:
- preflight checks
- optional `docker load` from `artifacts/offline/docker-images`
- `docker compose up -d`
- `alembic upgrade head`
- health checks:
  - `http://localhost:8000/health`
  - `http://localhost:3000`

### 3) Check status

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_status.ps1
```

### 4) Stop stack

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase4_stop.ps1
```

## Technician Notes

- Place organization KB file at:
  - `backend/data/knowledge_base/rig_fault_logs.xlsx`
- Ensure Ollama is running on host before startup.
- Default endpoints:
  - Frontend: `http://localhost:3000`
  - Backend: `http://localhost:8000`
