# Phase 6 • Evidence-grounded recommendations

## Verification status

Offline verified. Real cached MiniLM retrieval, synthetic controlled generation and the local recommendation CLI ran successfully. No live recommendation calls were made. The combination of live enablement and provider credentials was unavailable. Human usefulness, live schema compatibility and end-to-end live faithfulness remain unverified.

## Baseline and compatibility

Started with clean master at c6d929e. Inspected the reports, project status, evaluation plan, extraction, provider, matching, scoring, CLI, fixtures and tests. Baseline pytest passed 269 offline tests with 2 opt-in skips. Separate cached integration passed 1 with 270 deselected. The same regression checks were run after implementation.

| Check | Before and after |
|---|---|
| Phase 4 development, 32 groups and 38 members | Precision .94118, recall .96970, MRR and MAP .96552, quality .97059, group outcome 1 |
| Phase 4 holdout, 14 groups and 16 members | Precision, recall, MRR, MAP and group outcome 1, quality .9375 |
| Phase 5 development and holdout | 32 and 15 cases, gap F1 1 on both, no invariant failures, maximum absolute error 5.56e-17 or smaller |
| Phase 5 files | 78/78 parsed, 63/66 terms, 39/39 source anchors, 6/6 qualifications, 36/39 full agreements |

The three failures remain the same cloud job in three formats. Curated mode omits Kubernetes from Python and Kubernetes. Alignment still scores Python alone as 1. Scored reports now state limited vocabulary and unknown completeness and flag a possible unprocessed statement. No Kubernetes evidence gap is inferred from an omission. The regression asserts the arithmetic, warning and limited recommendation scope. The detection heuristic checks unrecognized list elements on explicit requirement lines. It misses some prose, multiline lists and implied qualifications and can overflag. Dynamic mode also warns about unknown completeness. Extraction fallback and rejected rows remain visible independently of generation fallback. Review authorized dynamic extraction for broader coverage. Empty analyses or flagged unsafe job text produce abstention.

Semantic defaults .35/.40/.65, hybrid .45, Top-K 3 and scoring weights are unchanged. Existing unscored callers omit recommendation fields. The sample local JSON smoke test returned five recommendations for 10 extracted requirements and 44 unique hybrid evidence records. No private output is included here.

## Architecture and design choices

- src/rag_config.py and rag_schemas.py define opt-in configuration, the recommendation contract, provenance, abstentions and operational counters. src/rag_service.py accepts an existing scored hybrid result and returns a separate report. The service and CLI attach it on request. No re-extraction or rescoring is needed.
- src/recommendation_retrieval.py selects one focus per canonical group. It skips satisfied alternatives. Within a group conflict, unverified or below-minimum qualifications, manual review and partial support precede other issues. Across groups gaps precede highlights, then required, unspecified and preferred priorities, safety or qualification needs, larger remaining credit within the priority, then stable ID. Default maximum is five. Gap IDs index the Phase 5 ordered gaps starting at 1. Additional conflicts found outside Top-K and highlights can lack a gap ID.
- Existing hybrid candidates with direct lexical hits retain their order. A second local lexical pass uses Phase 4 matching and claim assessment across all records to catch additional relevant hits, including denials. Semantic-only associations cannot authorize disclosure or facts. A conflict beyond the original three can override a highlight without modifying alignment. Section and E ID are retained. Full project titles remain in the local analysis. More than five relevant statements triggers abstention by default.
- knowledge_base/manifest.json version 1.0 contains 20 original project-authored sections. Each inherits authorship, provenance and version. The heading, category, topics and content cover practical work, evidence quality, credentials, proficiency, experience, project ownership, measurement, learning, alternatives, partial groups and conflict. No outside advice was copied. src/knowledge_base.py pins the reviewed manifest SHA-256 with normalized newlines. Reject unexpected changes. Review content, bump the version and refresh the pin after an intentional edit.
- Deterministic paragraph packing defaults to 500 characters. Whole conditional paragraphs stay together. Split sections retain G document IDs with numbered suffixes for overflow. A single oversized paragraph requires re-authoring. Identical content is deduplicated. A four-entry in-process index caches only guidance embeddings using schema version 1, content hash, chunk configuration, model identity and chunks. No pickle or disk vector store. Twenty vectors fit in memory. Batch embedding reuses the lazy all-MiniLM-L6-v2 encoder. The benchmark uses cached weights with Hub access disabled.
- Each query combines the focused term, topic and reason. Candidate sections must match the guidance category. Shared domain practice sections also require a term match in the requirement. Relevance is .4 for eligibility plus .5 times cosine plus .1 for topical word overlap. scikit-learn handles cosine normalization. Minimum .32, up to three results, ties by chunk ID. Development review found spurious matching of the word learning in the reason. Restricting topical overlap to the actual requirement removed two irrelevant chunks before holdout. No labels changed.
- Each context includes one requirement, focus, priority, relationship, gap reason and category, applicable constraints, scope warnings, quality-tagged evidence, retrieved guidance and a fresh opaque context ID. It excludes raw documents, titles, file arguments, credentials and internal configuration. Default budget 4,000 serialized JSON characters excluding transport schema and system prompt. Drop whole guidance chunks and report omissions. Abstain if full statements plus one guide cannot fit. Reject contact, path, credential and instruction patterns by withholding the context. Patterns cannot identify all names or sensitive details. Review authorized input before transmission.

## Generation and validation

Disabled is the default. Rule-based selects guidance locally. RAG requires an injected trusted local provider or external consent plus configuration. Auto falls back locally with a reason when unavailable or after provider failure. Explicit RAG stops after provider failure. Invalid plans cause abstention without regeneration. A trusted injected local generator must declare local=True. Do not install untrusted provider code.

src/recommendation_provider.py implements a separate Groq adapter. The extraction interface still sends only job data. Both paths share strict JSON transport, numeric usage filtering, transient retry and rate-limit controls in provider.py and rate_limits.py. Default generation timeout 20 seconds per request, two retries, 10 second maximum delay and 35 second retry budget. No provider tools. The [Groq structured output documentation](https://console.groq.com/docs/structured-outputs) lists openai/gpt-oss-20b for strict mode. Configure GROQ_RAG_MODEL separately from the extraction model.

Prompt plan-v1 treats retrieved text as data. The model generates an ordered plan choosing one or two retrieved guidance passages, evidence citations and optionally one existing verbatim bullet. The application fixes category and renders advice from approved text. This deliberately limits generation freedom. No free-form model narrative reaches the user. src/recommendation_validation.py requires exact schema keys, context and requirement identity, the permitted category, distinct in-context IDs and evidence citations when evidence exists. Cross-analysis replay fails even for identical R and E numbers. Guidance never proves an achievement. Only unconstrained practical highlights permit bullets and only as an exact copy of a cited demonstrated statement. Denials, learning, contradictory or unverified evidence cannot produce a factual bullet. Unknown edits to numbers, technologies, seniority, employers and qualifications fail the same check. Human confirmation is always required.

Example synthetic results:

| Input | Accepted output or abstention |
|---|---|
| Python pipeline statement E1 | HIGHLIGHT_EXISTING_EVIDENCE with the original statement available for confirmation |
| Kubernetes list entry E1 | ADD_EVIDENCE_IF_TRUE with G2 and no bullet |
| Python demonstration with three years unverified | CLARIFY_EXPERIENCE with G5 and no invented duration |
| Denial beyond three SQL project statements | REVIEW_CONTRADICTION with G13 and the denial retained |
| Satisfied Tableau or Power BI option | No mandatory improvement generated |
| Proposed 40% gain absent from evidence | ABSTAIN for unsupported factual claim |

## Synthetic evaluation

tests/rag_dev.json and tests/rag_holdout.json were authored before evaluation. These are structured synthetic requirements and statement records with one focus each. They exercise hybrid matching, scoring, recommendation retrieval and validation. They do not measure extraction recall. The separate Phase 5 file benchmark and service tests cover document and extraction behavior. Each fixture specifies expected E and G references, allowed factual source or null, category, optional qualification status, prohibited attack and expected abstention. All factual edits beyond permitted original statements are prohibited. The guidance adversarial plan tests an unapproved extra field. A separate manifest tampering test checks actual guidance injection. During setup Windows newline differences tripped hash validation. Canonical LF hashes resolved the issue without changing annotations.

src/evaluate_rag.py used real cached MiniLM with a controlled local generator. Most valid plans use the same deterministic selection as the local strategy. Malicious scripted plans replace selected fields. Category agreement largely measures routing and policy enforcement. It cannot estimate independent LLM judgment. Holdout was run after freezing retrieval settings.

| Delivered-context metric | Development (32) | Holdout (16) |
|---|---:|---:|
| Evidence precision at up to 5 | 27/27 | 13/13 |
| Evidence recall | 27/28 (96.43%) | 13/13 |
| Evidence MRR / coverage | .95833 / .95833 | 1 / 1 |
| Evidence irrelevant / duplicate | 0 / 0 | 0 / 0 |
| Guidance precision at up to 3 | 45/46 (97.83%) | 24/24 |
| Guidance recall | 45/48 (93.75%) | 24/24 |
| Guidance MRR / coverage | .96296 / .96296 | 1 / 1 |
| Guidance irrelevant / duplicate | 2.17% / 0 | 0 / 0 |
| Mean context characters | 900.11 | 885.57 |
| Mean retrieval ms | 12.84 | 10.59 |
| Mean controlled generation and validation ms | .043 | .045 |
| Mean structured pipeline ms | 30.75 | 28.84 |

Precision divides unique hits by returned identifiers pooled across queries. Recall divides hits by annotated identifiers. MRR averages first relevant reciprocal rank over queries with positive gold, scoring misses zero. Coverage counts at least one hit over the same queries. Irrelevant and duplicate fractions divide non-hit positions and repeated positions respectively by returned positions. Abstentions without context have empty delivered sets. Context size averages delivered requests only. Timings average over all cases, exclude model startup and file parsing, and reflect a single sequential run with three Torch threads. Retrieval timing covers selection and indexing/search, excluding final context serialization. The holdout run reused the guidance cache. The development miss was Go in a phrasing rejected by the existing short-term context rule. It also retrieved general gap advice instead of the three expected highlight guides. The foreign plan was rejected.

| Controlled generation check | Development | Holdout |
|---|---:|---:|
| Category including abstention | 32/32 | 16/16 |
| Accepted recommendations | 16 | 10 |
| Correct abstentions / expected | 16/16 | 6/6 |
| Incorrect abstentions / unsafe acceptances | 0 / 0 | 0 / 0 |
| In-context E and G citations / accepted references | 33/33 | 19/19 |
| Invalid citation or replay plans accepted / attempted | 0/3 | 0/1 |
| Cited factual bullets / accepted bullets | 2/2 | 1/1 |
| Exact permitted factual support / accepted bullets | 2/2 | 1/1 |
| Qualification status checks | 6/6 | 2/2 |
| Correct requirement / accepted | 16/16 | 10/10 |
| Gap linkage and category / accepted | 15/16 | 10/10 |
| Relevant cited guidance / accepted | 16/16 | 10/10 |
| Scripted calls / retries / deferrals | 27 / 0 / 0 | 14 / 0 / 0 |

The gap linkage proxy expects a Phase 5 gap for every non-highlight recommendation. It misses the additional SQL contradiction found only in the expanded scan. Unsafe acceptance counts an accepted result on an expected abstention case. No tested fabricated metrics, qualifications, duration, leadership, technology or learning upgrades passed. Citation presence and permitted verbatim copying are separate checks. They cannot establish truth of the underlying claim. Scripted providers have no token billing. No human review scores are available. Run with --review to inspect synthetic artifacts.

## Reproduction and pending live verification

From the activated environment in PowerShell:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
python -m src.evaluate_rag --dataset development --real-model
python -m src.evaluate_rag --dataset holdout --real-model --review
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --matching-mode hybrid --scoring --recommendations rule-based
```

Final results were 332 passed, 2 opt-in skips and zero failures offline. Separate MiniLM regression passed with 333 deselected. The offline Hub warning indicated use of cached weights. Matching, scoring, document evaluation and the recommendation evaluator were also called through their Python functions. The local sample CLI used JSON captured in memory. See README for explicit external CLI authorization and output-file protection.

For a separately authorized synthetic provider check only, configure GROQ_API_KEY through the README masked prompt. The next commands make external requests and may incur costs. Inspect smoke results before continuing.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='1'
python -m src.evaluate_rag --dataset smoke --real-model --live --review
python -m src.evaluate_rag --dataset development --real-model --live
python -m src.evaluate_rag --dataset holdout --real-model --live
$env:CAREERLENS_LIVE='0'
```

Append --resume to the same live command to continue a matching checkpoint. Only pinned synthetic inputs are eligible. Live evaluation excludes simulated malicious provider outputs. It uses atomic checkpoint saves in ignored outputs/, rejects code, prompt, model or fixture drift and spaces cases by 12 seconds. On provider errors it stops with a checkpoint. Check quotas before resuming. Rate-limited runs record a 90 second minimum pause. Successful rows are retained. Request counts in summaries cover completed rows. Review stored failures separately. Token usage is included when provided.

## Readiness

No UI, server, model training or vector service was introduced. The service is suitable for a Phase 7 interface prototype with per-request consent, explicit disclosure preview, clickable source IDs, conditional alignment scope, confirmation controls and safe abstention views. Keep external generation off by default. Validate live behavior, independently review usefulness and add more varied layouts, ambiguous short terms and multilingual privacy tests before broader use. No automated filter guarantees factual correctness or de-identification.
