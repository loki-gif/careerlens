# Phase 11.2 | Local container verification

## Recovery

Read git status -sb and git log -6 --oneline before continuing. Preserve outputs/phase112/baseline/history.json and use existing build cache.

- [x] Verified clean master 25170a857a132cd9f2973550a8c9d42004105883, no remote or project AGENTS.md. Read Phase 11.1 security, operations and regression guidance. Inspected manifests, loader, routes, UI and environment.
- [x] Started stopped Docker Desktop. Linux x86_64, 8 CPUs, 8,004,468,736 bytes memory, about 242 GB free on host, no running containers or pre-existing CareerLens Compose project. Host port 8080 free. Inventoried 1,629 existing outputs.
- [x] Verified revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 via local cache ref and Hugging Face API, matching 11 Git blob or LFS digests. Linux CPython 3.13.13 resolved 58 hashed CPU wheels. Model downloader and allowlisted context in docker/ and .dockerignore.
- [x] Built restricted backend and static UI. Base images pinned by digest. Dockerfiles, backend/container.py, nginx.conf, same-origin client, compose.yaml and .env.example. Cold project builds 419.60 and 87.60 s with base images present, Compose cached build plus healthy startup 53.05 s.
- [x] Validate Compose, security, isolation, offline replay, browser, restart and expiry.
- [ ] Compare host and Docker, check historical files, finish documentation and commit.

Checkpoint 9245909 pinned the model and lock. Both services healthy at 127.0.0.1:8080. Native tests 734 + two cached, frontend 56, native PDF suite 12. Checkpoint e3d8801 introduced the services. Host comparison and network-none inference passed. Upgraded both installed pip copies from 26.0.1 to pinned 26.3 after eight initial advisory entries. Scout login unavailable. Final Compose inspection, lifecycle and hashes passed. Next review missing-asset startup, PDF text comparison, documentation and checkpoint. Do not publish or enable live providers.
