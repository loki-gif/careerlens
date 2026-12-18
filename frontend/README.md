# CareerLens frontend

## Phase 8.1 extraction

Select Local NLP for offline job processing or Hybrid NLP + AI for local processing with optional named-tool enrichment. Inspect the local details on the overview and open Requirements for group provenance. Permission for job extraction never approves resume guidance. From the repository root run `python -m scripts.browser73 --mode nlp` with cached MiniLM, Edge and installed frontend dependencies. This uses synthetic fixtures and blocks the external transport. [Results](../docs/PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md).

## Phase 7.3 | Local verification

See the [testing guide](../docs/FULL_STACK_TESTING_GUIDE.md) for startup checks, isolated browser runs and provider permissions. Run python -m scripts.browser73 --mode local from the repository root with cached MiniLM. Run controlled separately with --ttl 30. Inspect generated browser JSON before reporting engine coverage.

Use a trusted Windows computer with the existing Python environment and cached MiniLM model. Verified with Node 26.15.0, npm 11.21.3 and Microsoft Edge. Start in the repository root.

## Terminal 1

```powershell
.\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE='1'
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

## Terminal 2

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173. Select tests/api/synthetic.txt from the repository, paste "Required: Python and SQL", leave curated selected and analyze. Open Recommendations to generate local guidance. Export before deletion or expiry. Both terminals can be stopped with Ctrl+C.

Configuration is optional. Set VITE_API_URL to an HTTP localhost or 127.0.0.1 origin before launch to change the API port. VITE_DEADLINE_MS defaults to 240000. Never set a provider key in frontend configuration. The default path works without one. Browser history can include the temporary route identifier. Use a private local session and keep exports private.

## Verification from frontend

```powershell
npm.cmd run generate
npm.cmd run typecheck
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run smoke
```

Generation reads ../docs/openapi.json and replaces src/schema.ts. Review the diff. Unit tests mock HTTP in memory. Smoke requires both servers at their default ports, installed Edge and a cached model. It submits synthetic data, generates local advice, previews without approving, downloads JSON and deletes its reports. It writes screenshots to ../outputs/phase72/screenshots. Keep that directory private and untracked. Run smoke with a provider-free backend.

See [architecture](../docs/FRONTEND_ARCHITECTURE.md), [design](../docs/DESIGN_SYSTEM.md) and [verification](../docs/PHASE_07_2_FRONTEND_IMPLEMENTATION_REPORT.md).
