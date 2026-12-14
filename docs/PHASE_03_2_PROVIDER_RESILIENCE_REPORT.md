# Phase 3.2 provider resilience and extraction quality

14 December 2026 • Offline verified. Revised live verification pending.

## Evidence and starting state

Started clean on master at `1b739a8` following Phase 2 `1979352`. The existing Python environment ran 97 offline tests with zero failures and two skips in 3.19 seconds. The following live baseline comes from the user's earlier execution. No original result JSON was located in the workspace. No historical results or development annotations were rewritten.

| Historical development run | Result |
|---|---:|
| Completed jobs | 10/15 (66.67%) |
| Failed jobs | 5 rate limits |
| Gold, predicted, correct groups | 44, 28, 27 |
| Overall precision, recall, F1 | 96.429%, 61.364%, 75.000% |
| Conditional precision, recall, F1 | 96.429% each |
| Priority and category accuracy | 27/27 and 22/27 |
| Alternatives | 2/2 |
| Valid references | 28/28 |
| Duplicates and unsupported by annotation | 0 and 1/28 (3.57%) |
| Total time | 38.844 seconds |

The 10 completed jobs had 28 expected groups. Conditional recall uses 27/28 while overall recall uses 27/44. Earlier per-call latency, wait time, usage, attempt counts and matched-line grounding were unavailable. No revised live call was made. The process lacked GROQ_API_KEY and the dynamic evaluator returned its missing-key status. Mock tests supply no live accuracy measurements.

## Investigation and recovery

The old synchronous loop sent consecutive jobs and slept one and two seconds between attempts. It ignored recovery signals. [Groq's rate-limit documentation](https://console.groq.com/docs/rate-limits) describes organization-level limits, model-specific allowances, requests and tokens per minute and per day, and possible separate input/output token limits. The request limit, remaining and reset headers describe requests per day. The corresponding token headers describe tokens per minute. Retry-After is seconds for a 429. Check the organization's Limits page for effective quotas.

A burst or a recovery interval exceeding three seconds could explain the failures. Daily exhaustion, other organizational traffic and model-specific limits remain possible. The historical error text alone cannot distinguish these. No account quota was assumed.

- The provider records HTTP status, numeric allowlisted limits, remaining amounts and reset durations, safe quota classes, wait seconds, successful response timing and token counters. It does not retain raw bodies, provider messages or authentication headers.
- Default policy allows two retries after the initial attempt, a 60 s maximum individual sleep and 90 s per-job retry budget. The budget checks elapsed time including completed requests before scheduling another retry. It does not interrupt an in-flight request. The socket timeout remains 20 s. Maximum configurable retries is 10.
- Honor the longest applicable Retry-After or exhausted-bucket reset. Parse compound durations such as 2m59.56s. With no positive recovery hint, use exponential waits starting at one second times uniform jitter from 1 to 1.5. Never shorten an oversized hint to fit a budget. Explicit daily exhaustion or exhausted total quota defers immediately. Authentication and configuration errors are not retried. Transient network faults and selected 5xx/408 responses are bounded.
- Benchmark CLI calls are sequential with a five-second default delay between dynamic jobs. The README suggests eight seconds as an initial setting, without claiming quota sufficiency. Terminal rate limits pause the batch. Outstanding reset times persist across resumes. No key rotation.

## Checkpoints and measurement

See [README](../README.md) for commands. Use a new `--output outputs/name.checkpoint.json`. Completed synthetic records are saved after each job via a flushed temporary file and atomic replacement. Use one writer. Interruptions during a request can require repeating that single uncommitted job. Plain `--resume` continues unattempted entries. Add `--retry-failed` to revisit failures, rejections, fallbacks and explicit deferrals, retaining accepted and partial jobs. A partial job contributes only validated rows. Valid empty responses count as completed. A resumed job preserves earlier diagnostics in history.

Compatibility uses a version, dataset name and SHA-256, mode, provider, model, prompt digest and source digest including validation, normalization and scoring. Conservative code checks can invalidate results even on formatting changes. Each invocation records its own pacing and retry policy so operational changes are allowed. Historical predictions cannot be imported into this version. Outputs and checkpoint filenames are ignored in Git.

The saved summary recomputes all latest outcomes. Overall recall includes every expected group. Conditional metrics restrict expected groups to accepted and partial jobs. Original exact matching uses normalized members and relation per job with one credit per gold group. Priority/category and matched grounding use matched groups. Validity checks every predicted source slice. Unsupported-by-annotation is a proxy. Duplicate and unsupported rates use all predictions. ANY_OF and ALL_OF use all respective gold groups. Attribute accuracy requires exact group recovery and normalized agreement over explicitly annotated attributes only. The original dataset has no such duration or level labels and reports null.

Reliability separates failed, deferred and successful jobs. Unattempted jobs count as deferred. HTTP 429 counts include recovered events. Request attempts, internal retries, historical rate deferrals and waits accumulate across resumes. Mean successful HTTP response time covers parsed responses. Extraction total_ms uses latest job timings. reliability.elapsed_ms includes historical attempts and pacing but excludes offline time between invocations and checkpoint I/O.

## Error analysis and changes

| Earlier affected job | Evidence and response |
|---|---|
| DevOps Engineer | 429, three groups unavailable |
| Cloud Engineer | 429, three groups unavailable |
| Database Administrator | 429, three groups unavailable |
| Business Analyst | 429, three groups unavailable |
| Data Scientist | 429, four groups unavailable |
| Backend Developer | Docker experience would be an advantage. The generic wrapper conveys no separate duration or job duty. Normalize to Docker with the original preferred statement retained. |
| Data Analyst | Tableau OR Power BI and Excel were labeled technical. Both are products. |
| Full Stack Developer | MongoDB and PostgreSQL were labeled technical. Both are databases. |
| AI Engineer | PyTorch was labeled a platform. Treat libraries and frameworks as technical. |

The other six jobs had no additional reported mismatches. The five 429s account for 16 of 17 missed groups. Do not attribute these misses to NLP. These historical observations informed development changes. A new run is necessary to determine remaining errors.

Ground terms against verbatim source spans before stripping generic knowledge, familiarity, proficiency or experience wrappers. Keep explicit durations and proficiency separately, retain capability phrases such as SQL joins and preserve credential names, professional experience and user experience. Preserve original source text, offsets and logical relationships. The revised strict prompt separates languages, query languages, techniques and frameworks (technical) from products, tools, databases and infrastructure (platform). Narrow hints correct known homogeneous technology groups only. Unknown technologies remain eligible. Material duration takes experience priority. Explicit degrees, credentials and responsibilities retain their categories. Interpersonal capabilities are soft skills and specialized fields are domain knowledge. Category corrections generate warnings.

## Tests and separate holdout

- `python -m pytest -q --tb=short` gave 139 passed, 0 failed, 2 opt-in skips in 3.20 s. New cases include interruption, compatibility, conditional metrics, safe transport, quota recovery, normalization and taxonomy.
- `python -m pytest -q -m integration --tb=short` with offline Hub mode and CAREERLENS_INTEGRATION=1 passed 1, failed 0, deselected 140 in 10.39 s. MiniLM sample retained 10 requirements, 43 raw and 42 unique evidence records, 17 ranked matches. No semantic settings changed.
- `python -m src.evaluate --mode curated --dataset development` completed 15/15 in 3.324 ms. 11/17 predictions matched 44 gold groups. Precision 64.71%, recall 25%, F1 36.07%, priority and category each 90.91%, duplicate 0%, unsupported 5.88%, matched grounding and source validity 100%, alternatives 0/2, conjunctions 0/4.
- `python -m src.evaluate --mode curated --dataset holdout` completed 5/5 in 1.943 ms. Zero predictions for 15 groups, undefined precision, zero recall and F1. Duration 0/2, proficiency 0/2, alternatives 0/1, conjunctions 0/2. No provider usage. Both curated conditional results equal overall results.
- `tests/holdout.json` was authored before execution. It covers geospatial, embedded, search, analytics and mobile roles with new terms, generic wording and separate heading lines. Extraction still requires terms within one physical line. Holdout labels were not tuned. Neither dataset establishes generalization. Dynamic results for both remain unmeasured.

## Readiness

Hold Phase 4. Prior 85% development precision, recall and F1 targets remain historical. New goals are 100% completion, at least 90% overall precision, recall, F1, priority and category, 2/2 alternatives, 100% valid references, zero unsupported predictions, duplicates, unexplained failures or regressions. Offline regression passed. Require fresh synthetic verification and inspect diagnostics before declaring the remaining goals met. This local checkpoint is offline verified only.
