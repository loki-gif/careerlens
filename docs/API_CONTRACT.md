# CareerLens local API v1

## Phase 11.1 | Temporary state and request boundary

The browser requests GET /api/v1/analyses/{analysis_id}/export?revision=N with the active nonnegative revision. A mismatch returns 409 ANALYSIS_CHANGED. Legacy callers omitting revision receive the current analysis. The filename is CareerLens-analysis.json. JSON includes sensitive details. Report PDF and roadmap version contracts remain in effect. A published entry changes the recommendation preview binding, including after a progress save. Obtain a fresh preview before approving another request.

POST and PATCH have a 30-second default receive deadline (408 REQUEST_TIMEOUT). Send multipart for analysis creation and application/json for other nonempty write bodies (415 JSON_REQUIRED). Additional 413 codes include PDF_EXPANSION, PAGE_LIMIT and ARCHIVE_LIMIT. The API returns no-store, nosniff, frame denial, no-referrer and permissions restrictions. See [configuration](DEPLOYMENT_READINESS.md) for the explicit origin allowlist and environment settings. Health remains a liveness check.

## Phase 10 | Binary downloads

POST `/api/v1/analyses/{analysis_id}/reports/alignment` and `/api/v1/analyses/{analysis_id}/reports/roadmap` return application/pdf attachments. Pass the matching analysis_id, revision and optional disclosure flags. Roadmap also requires the current plan identity and version. See [request examples and failures](PDF_REPORT_GENERATION_GUIDE.md) and [OpenAPI](openapi.json). Existing JSON exports remain available.

## Phase 9 | Temporary roadmap

Under /api/v1/analyses/{analysis_id}/roadmap the following operations return a RoadmapView. All responses follow the existing no-store and loopback rules. The JSON export is separate from analysis export.

| Method | Suffix | Behavior |
|---|---|---|
| GET | base | Current view or null plan. A stale plan returns stale=true without its content. |
| POST | base | Explicit generation or replacement. Supply analysis_id, revision, plan_id, version from GET and preferences. First creation uses null plan_id and version 0. |
| PATCH | /tasks/{task_id} | Same identity fields plus change containing status, studied (whole hours 0–999) and note (up to 400 characters). Save returns the new version. |
| GET | /export | Supply plan_id, version and revision as query parameters. Downloads the current JSON view including notes. |

Preferences include weeks, hours, level, format, role and choices keyed by active member text. See [generated schemas](openapi.json). POST also confirms preference changes. Unknown fields are rejected. Use the latest view for writes. A stale version, cross-analysis body or invalidated export returns 409. Missing tasks, deleted or expired analyses return 404. Invalid fields or scope return 422. The 16 KiB body limit applies to POST and PATCH. Size overflow returns 413 and store exhaustion returns 503. No write extends expiry.

Deployment may tighten the defaults using CAREERLENS_ROADMAP_ plus WEEKS (12), HOURS (20), GOALS (48), TASKS (96), RESOURCES (48), NODES (128), NOTE (400), BYTES (512000). Values are positive integers. The hard bounds still apply. Oversized plans are rejected atomically. This single-user local API has no identity authentication. Keep analysis identifiers and downloaded files private.

## Phase 8.3 | Local reliability

Wire shapes are unchanged. Local statement decisions continue to use accepted, review or excluded. A review reason starting with `partial:` indicates retained requirements with unresolved context. Mention identifiers prefixed `phrase:` are local rule identifiers. A candidate method of `RELATED` has no direct lexical hits and carries insufficient evidence. Review and recommendation authorization remain revision-bound.

## Phase 8.2 review

All paths below are relative to /api/v1. GET analyses/{analysis_id} and its export now include review with current items, machine originals, listed sources, dismissed offsets and up to 20 revision summaries. Results, alignment and metadata.requirement_count cover active items. metadata.extraction records the initial extraction. Original decoded job text is retained in the same temporary entry for exact validation. Only listed slices are selectable.

- GET analyses/{analysis_id}/requirements returns Review with history.
- POST analyses/{analysis_id}/requirements/validate returns a proposed Review without publishing. Recalculated in this preview indicates planned work. Recommendation target count is available after apply.
- POST analyses/{analysis_id}/requirements/revise accepts the same Draft and returns the complete updated Analysis. A successful apply consumes the expected revision. No implicit retries.
- GET taxonomy/search?q=postgres returns at most ten distinct local suggestions. Use labels, aliases or an exact concept ID, up to 180 characters.

Example body for both POST operations, substituting the actual analysis identifier and revision.

~~~json
{
  "analysis_id": "example",
  "expected_revision": 0,
  "changes": [{
    "action": "add",
    "value": {
      "text": "Dashboard tools",
      "priority": "PREFERRED",
      "category": "TOOL_OR_PLATFORM",
      "skills": ["Tableau", "Power BI"],
      "relationship": "ANY_OF"
    }
  }]
}
~~~

Use target for confirm, edit, exclude, restore and reset. Edit and add take a full value. Add optionally takes source with start, end and text copied verbatim from the list. Dismiss and reopen take source. Use reset_all alone with confirmed set to true. The API forbids extra fields. Within a batch target each existing ID once. Maximum 40 operations, 10 members, 180 characters per label or member, 500 per note, 16 KiB JSON body, 200 total items for additions and 200 applied revisions. Normal TTL and store capacity still apply.

Invalid input returns 422, oversized input 413, unavailable analysis 404, stale revision or concurrent change 409, and failed calculation or insufficient store capacity 503. Fetch current state after a conflict. Preview and Recommendations carry revision. Approve only a preview of the current revision. See [schema](openapi.json) and [architecture](RECOMPUTATION_AND_REVISION_ARCHITECTURE.md).

### Phase 8.1.1

metadata.extraction.local.reconciliation_ms measures the proposal decision loop in milliseconds, excluding the final group merge. IDs of already accepted local groups remain stable within enrichment. When a duty retains narrower tool members, requirement.text may include more context than skills. Source offsets still refer to the submitted input.

## Phase 8.1 additions

GET /api/v1/configuration returns taxonomy_available, taxonomy_version and enrichment_available. POST /api/v1/analyses accepts extraction_mode local or hybrid as well as curated, dynamic and auto. Use multipart allow_external_job=true only with explicit job approval. Local ignores that permission. Hybrid works without it. The response metadata.extraction.local includes statement decisions, conflicts, timings and counts. A filtered statement can have empty text and zero width. Unknowns are review-only. Group method and extraction method have different scopes. No change to recommendation preview tokens, expiry, deletion or export privacy. See [OpenAPI](openapi.json).

## Phase 7.4 additions

metadata.extraction adds initial_accepted (validated rows before recovery and merging), initial_uncovered, recovered_lines, recovered (validated corrective rows), remaining_rejected, category_conflicts, semantic_requests, omission_requests, rejected_lines and planned_processed. Accepted is still the final unique group count. Rejected includes all attempts. Remaining rejections subtract at most one original rejection per recovered line. Corrective counts length splits. Retries count transport retries. Requests includes transport attempts. Diagnostics phase identifies initial, semantic or omission batches. Global line numbers start at one.

Source positions are zero-based Unicode code-point offsets in the exact decoded text received by the extractor. End is exclusive. Browser multipart text fields normalize newlines to CRLF. File inputs follow their own decoder. JavaScript UTF-16 string indexes may differ after characters outside the BMP. Never infer complete coverage from planned_processed. Source text retains the original duty when skills contains narrower identities.

## Phase 7.3 | Local verification

API v1 adds extraction scope, counts, usage and per-batch diagnostics under metadata.extraction. See [fields and failure codes](EXTRACTION_RELIABILITY.md). Line keys are strings. A successful analysis can contain PARTIAL_EXTRACTION. Read method and fallback before interpreting scores. Null alignment must remain distinct from zero. Configuration reports setup separately from connectivity and consent. Regenerate frontend/src/schema.ts with npm.cmd run generate from frontend.

Use http://127.0.0.1:8000 with one worker. API schema version v1, application 0.7.1. [OpenAPI JSON](openapi.json) is generated by the running application. Swagger is at /docs. No authentication. Use only on a private single-user development computer. The client must never embed provider keys.

## Operations

All paths below except /health are relative to /api/v1. Responses are JSON except successful deletion. Application data responses carry Cache-Control no-store, X-Request-ID and nosniff.

| Method | Path | Request | Success |
|---|---|---|---|
| GET | /health (root) | None | 200 status, application_version and api_version |
| GET | /configuration | None | 200 accepted formats, byte and character limits, modes, policy, provider availability and consent description |
| POST | /analyses | multipart/form-data | 201 Analysis |
| GET | /analyses/{analysis_id} | None | 200 Analysis |
| DELETE | /analyses/{analysis_id} | None | 204 empty |
| POST | /analyses/{analysis_id}/recommendations/preview | No body | 200 Preview |
| POST | /analyses/{analysis_id}/recommendations | application/json | 200 Recommendations |
| GET | /analyses/{analysis_id}/evidence/{evidence_id} | None | 200 EvidenceView |
| GET | /guidance/{guidance_id} | None | 200 Guidance |
| GET | /analyses/{analysis_id}/export | None | 200 JSON attachment containing Analysis |

### Create

Send resume as a binary TXT, PDF or DOCX part. Send exactly one job_text string or job_file binary part. Omit unused fields. Optional extraction_mode is curated (default), local, hybrid, dynamic or auto. Optional allow_external_job is the lowercase multipart string true or false (default). Duplicates and unknown fields are rejected. Set browser FormData directly so the browser supplies the boundary. MIME type alone is never sufficient.

Local PowerShell example from the project root while Uvicorn is running:

```powershell
$root = 'http://127.0.0.1:8000'
$v1 = "$root/api/v1"
curl.exe -sS "$root/health"
curl.exe -sS "$v1/configuration"
$a = curl.exe -sS -F "resume=@tests/api/synthetic.txt" -F "job_text=Required: Python and SQL" "$v1/analyses" | ConvertFrom-Json
$url = "$v1/analyses/$($a.analysis_id)"
Invoke-RestMethod $url
Invoke-RestMethod "$url/evidence/E1"
$r = Invoke-RestMethod -Method Post "$url/recommendations" -ContentType application/json -Body '{}'
$gid = $r.recommendations[0].guidance_refs[0]
Invoke-RestMethod "$v1/guidance/$gid"
Invoke-RestMethod -Method Post "$url/recommendations/preview"
curl.exe -sS "$url/export" -o "analysis-$($a.analysis_id).json"
Invoke-RestMethod -Method Delete $url
```

The example uses only local processing. With the supplied fixture the two requirements yield .5 conditional alignment, full assessment coverage and bounds .5 to .5. Treat the exported file as private. Use a fresh analysis before the following optional examples.

### Response mapping

- Analysis has api_version, analysis_id, scope, metadata, results, evidence, alignment and nullable recommendations. The API always runs hybrid matching and scoring. Its initial recommendation value is null. No raw uploaded bytes are returned.
- metadata.extraction includes requested_mode, method, fallback, fallback_reason, warnings, by_priority, by_category, provider, model and elapsed_ms. Check method and warnings even if the score is 1. metadata.config reports the effective engine settings. The request-specific consent decision is separate.
- Each results row contains requirement (id, text, sources, priority, category, relationship, skills and qualifications), members, outcome and explanation. Members carry constraints, evidence_quality and candidates with evidence_id, method, similarity, hits and assessment. Cosine is a retrieval signal only.
- evidence entries contain evidence_id and statement. Resolve E1 in its own analysis only. The same E1 in another analysis denotes that analysis's first record. EvidenceView links to returned hybrid candidates by requirement_id and member with assessment and constraints. Additional lexical matches found during recommendation review may lack candidate links. Guidance wraps the approved chunk with id, document, title, content, categories, topics, author, provenance and version.
- alignment contains policy_version, policy, assessable_alignment, coverage, lower, upper, coverage_by_priority, total_weight, assessable_weight, unresolved_weight, counts, contributions, gaps and warnings. Fractions are in [0,1]. Null means unavailable. Show conditional alignment with coverage and both bounds over extracted groups. Label as evidence alignment. Do not infer ability or hiring probability. Group results by requirement.priority. Preserve original requirement_ids when showing deduplicated contributions.
- Recommendations includes analysis_id, requested_mode, actual_mode, fallback, fallback_reason, provider, model, extraction_method, warnings, recommendations, decisions, abstentions, retrieval, guidance_sources, usage, requests, original_requests, correction_requests, retries, deferrals, retrieval_ms and generation_ms. Each accepted item carries title, explanation, suggested_action, optional verbatim suggested_bullet, limitations, validation, requires_confirmation and source refs. Inspect item.mode for mixed results. A 200 may include abstentions or no recommendations. A decision can be VALID, GUIDANCE_ONLY, REJECTED or FAILED. Never represent a fallback as LLM success.

### Provider consent and preview

Two independent decisions are required. No key or authorization is needed for local use. Explicit dynamic extraction needs allow_external_job=true and sends eligible job lines to Groq. Auto without consent forces curated with visible fallback. Authorized auto may fall back after provider failure. Never upload a resume as a job. Check the job and remove personal details before authorization.

For recommendations, send {} or {"mode":"rule-based"} locally. {"mode":"auto"} without consent stays local and records fallback. Explicit rag without consent returns 403. Browser flags for resume processing are strict JSON booleans. Preview first. The preview computes the existing selection and guidance locally using a capture adapter, with no Groq request. Display provider, model, contexts, exclusions and warnings. Each context contains the selected terms, evidence statements, section, IDs, qualities, gaps, guidance content and IDs, constraints and scope. Contact and injection checks can miss private details. The preview shows context data, excluding the fresh per-call nonce. It does not show the full HTTP envelope, authorization header, system message or response schema.

Approval is an HMAC over the analysis ID, generation contract version, provider, model and ordered context data. It is specific to the server process and valid only for matching context while the analysis exists. It is reusable for unchanged data and is not authentication. Require a fresh explicit confirmation in the UI for every request. The server recomputes the preview, compares the token and checks each outgoing context again. No token grants permission without the separate boolean. A provider abstention remains an abstention. The last successful report replaces the previous report. In-flight deletion does not cancel already initiated processing.

```powershell
# Local only. First create a new analysis and set $url.
$p = Invoke-RestMethod -Method Post "$url/recommendations/preview"
$p | ConvertTo-Json -Depth 20
# EXTERNAL. Only after reviewing and approving all shown data for Groq.
$body = @{mode='rag'; allow_external_resume_context=$true; preview_token=$p.preview_token} | ConvertTo-Json
Invoke-RestMethod -Method Post "$url/recommendations" -ContentType application/json -Body $body
```

### Errors and state

```json
{"error":{"code":"ANALYSIS_NOT_FOUND","message":"Analysis missing or expired. Submit it again.","request_id":"opaque","retryable":false}}
```

| HTTP | Typical causes | UI behavior |
|---|---|---|
| 400 / 415 / 422 | Multipart, filename, format, malformed content, missing text, encrypted PDF or input options | Fix input. NO_PDF_TEXT needs extractable text. |
| 403 | LOCAL_ONLY, JOB_CONSENT_REQUIRED or CONSENT_REQUIRED | Check origin or obtain the appropriate authorization. |
| 404 | Missing or expired analysis, unrecognized evidence or guidance | Clear stale analysis state or check ID. |
| 409 | STALE_PREVIEW or ANALYSIS_CHANGED | Reload, preview again and confirm. |
| 413 | File, body, extracted text, archive or page limits | Reduce input. |
| 429 / 502 / 503 / 504 | Provider limit, invalid response, failure, unavailable config/model, busy, full store or timeout | Inspect code and retryable flag. Avoid blind retries of external requests. |
| 500 | INTERNAL_ERROR | Display request ID only. |

Default lifetime 900 seconds from creation, unaffected by reads or recommendation updates. Capacity 20 analyses and 32 MiB of serialized records. Deletion removes application-held state. Restart clears everything. No secure erasure or deletion at a provider is implied.

### Phase 7.2

Generate TypeScript definitions from docs/openapi.json using openapi-typescript and pin that tool in the future frontend. Regenerate and review diffs on contract changes. Keep analysis and evidence IDs paired. Use multipart for creation and JSON for generation, omit browser credentials, avoid localStorage and display untrusted text as plain text. Allowed browser origins are http://localhost:5173 and http://127.0.0.1:5173 plus same-origin documentation. Frontend dependencies are managed separately in frontend/package-lock.json.
