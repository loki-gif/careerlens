# Phase 11.1 | Security and reliability

## Recovery checklist

Run git status -sb and git log -5 --oneline to identify the latest local checkpoint. Preserve outputs/phase111/baseline/history.json. No live AI, remote, storage or container work.

- [x] Audited clean master b75afcf6dba1ac32f9eb5694a3e40256d21f7b36. No AGENTS.md, remotes or cancelled storage changes found. Inspected previous reports, API, frontend, providers, manifests, startup and privacy controls.
- [x] Fingerprinted 1,398 existing outputs. Isolated baseline 713 passed, 3 skipped, cached integrations 2 passed, UI 56 passed. npm audit reported zero. Added scripts/audit111.py for integrity, history and package checks.
- [x] Bound upload expansion, slow request bodies, shutdown retention and browser response policies. Verify with synthetic tests.
- [x] Verify consent, adversarial inputs, export freshness and browser recovery.
- [ ] Run regression replays, resource benchmark, dependencies, integrity and final review.

Checkpoint 0e6cc5e recorded baseline. Backend, provider guards, regenerated schema and tests/api/test_security111.py passed 106 API tests with one optional skip. PyPI returned zero active findings for 85 packages. No secret patterns across 528 history blobs. Checkpoint e0f8c3c hardened the API. Browser harness and frontend changes passed 21 Edge scenarios, 20 axe scans, lint, type checking, production build and 56 UI tests. Offline replays matched historical metrics. Next review final results and publish security and deployment guides.

Initial findings. Existing controls already include pre-parser admission, a bounded store, secure random IDs and periodic purge. Missing explicit shutdown clear, no body deadline, PDF text limited after a second parse, DOCX limits based on aggregate size without ratio checks. Anonymous public exposure remains blocked.
