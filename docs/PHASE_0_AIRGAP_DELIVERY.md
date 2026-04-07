# ARIA v2 Air-Gapped Delivery Blueprint (Phase 0)

## Objective
Deliver ARIA v2 to an air-gapped organization PC using downloadable artifacts, with source in Git and large binaries in Git LFS or separate repos when needed.

## Environment Assumptions
- Organization machine has:
  - Docker Desktop
  - Ollama with `llama3`
- No internet access in org environment.
- Transfer medium is offline (USB/internal secure transfer).
- Git clone/pull is not required on org machine; artifacts are downloaded as files and copied.

## Delivery Channels
1. Source code repository (regular Git):
   - Application code
   - Config templates
   - Setup/start scripts
   - Technician docs
2. Large artifact repositories (Git LFS / separate repos as needed):
   - Python wheelhouse
   - Frontend offline dependency cache or prebuilt UI bundle
   - Optional runtime bundles (database seed backups, archives)

## Split Policy
- Keep source repo lean.
- If any single artifact is large (target guideline: > 100 MB), move it to an artifact repo.
- If one artifact repo becomes too large for practical transfer, split by category:
  - `aria-v2-wheelhouse`
  - `aria-v2-frontend-offline`
  - `aria-v2-runtime-assets`

## Raw Download Manifest
Each release should include a machine-readable manifest (JSON/CSV) with:
- filename
- version/tag
- SHA256
- destination path in project
- install/use step reference

## Setup Contract
Phase 5 setup script will assume:
1. Technician copied all artifacts into prescribed folders.
2. `.env` is filled from template.
3. Knowledge base Excel is placed in designated data folder.

## Current Constraints Identified
- This workspace currently is not a Git working tree (`.git` missing), so push/publish cannot be executed from here until repo context is available.
- Large local folders (e.g., `node_modules`, `chromadb` data) must not be treated as source deliverables.

## Next Execution Steps
1. Complete Phase 1 rebrand to ARIA v2 (UI + app labels).
2. Phase 2 robustness for sparse/empty Excel cells.
3. Phase 3 offline dependency packaging and artifact directory conventions.
