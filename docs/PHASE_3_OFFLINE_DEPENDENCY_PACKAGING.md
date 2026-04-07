# ARIA v2 Phase 3: Offline Dependency Packaging

This phase prepares offline artifacts so the organization machine can install and run without internet.

## Artifact Layout

All generated artifacts are stored under:

`artifacts/offline/`

Subfolders:
- `python-wheelhouse/` -> backend Python `.whl` files
- `npm-cache/` -> frontend npm offline cache
- `frontend-dist/` -> prebuilt frontend static bundle
- `docker-images/` -> backend/frontend/postgres/redis image archives (`.tar`)
- `manifest/` -> SHA256 checksums

## Prepare Artifacts (connected machine)

Run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase3_prepare_offline_artifacts.ps1
```

Optional skips:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase3_prepare_offline_artifacts.ps1 -SkipDockerImages
```

## Install Offline Artifacts (organization machine)

Load Docker images only:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase3_install_offline_deps.ps1
```

Also install host Python deps from wheelhouse:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase3_install_offline_deps.ps1 -InstallHostPythonDeps
```

Also install frontend node modules from npm cache:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/delivery/phase3_install_offline_deps.ps1 -InstallFrontendNodeModules
```

## Notes

- If runtime is fully Dockerized, host Python/Node installs are optional.
- `checksums.sha256.txt` should be validated after transfer before setup/start.
- If artifact folder size becomes too large, move `artifacts/offline/*` categories into separate repos.
