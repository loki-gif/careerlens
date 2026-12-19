# Extraction reliability

## Phase 8.3 | Local reliability

See the [local scope definitions](REAL_WORLD_REQUIREMENT_INTERPRETATION_GUIDE.md). Processed lines, inspected statements, merged groups and assessment coverage use different denominators. Review unrecognized parents and partial coordination before interpreting alignment.

## Phase 8.1.1

Flat degree alternatives preserve complete specializations. Direct action-object duties retain task wording. Multiword unknowns remain review-only. Enrichment rejects non-single and qualification proposals before merging and appends new IDs after accepted local groups. Legacy lexical audits still flag some approved aliases. Exact spans and lexical support are reported separately. [Frozen results](PHASE_08_1_1_LIVE_HYBRID_VALIDATION_REPORT.md).

## Phase 8.1

Local extraction preserves evidence-free review terms and original offsets. Hybrid may return method local with no calls, rejected proposals or provider failure. Check status, local.enrichment and fallback together. ALL_PLANNED_SECTIONS_PROCESSED does not establish semantic completeness. [Decision rules](LOCAL_NLP_ARCHITECTURE.md) and [error counts](PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md).

## Phase 7.4 archive

## Semantic validation and recovery

The job-v4 prompt retains the strict closed schema. It requests ordered verbatim members and explicit arity. A binary expression can be repaired only when both operands are supplied, the connector is explicit and the statement matches a narrow form. Missing members, overlapping terms, uncertain lists, compatibility claims and example-only technologies require rejection or review. Broad illustrative lists stay in the source. Explicit subskills such as SQL capabilities may still form an ALL_OF group.

Canonicalization runs after grounding. Limited wrappers around named tools and proficiency are separated from the original duty. Duration, proficiency, group logic and distinct action contexts remain in extraction identity. Equivalent occurrences keep source order and all references. Conflicts retain the first category with a warning. Source priority takes precedence. Existing scoring may still consolidate overlapping skill-level contributions. No new scoring policy was introduced.

After the initial pass, up to two small corrective batches target rejected lines without an accepted reference first, then likely omissions. Each targets at most 900 planned characters and 10 complexity units subject to indivisible blocks and the existing global caps. Only eligible statements are reused. Priorities retain global IDs. Recovery uses the same validation. A wholly empty response without identifiable rejected lines does not trigger resubmission. Failed recovery preserves a partial result. No recursive semantic correction. The browser deadline is 240 seconds and the backend scheduling budget remains 150 seconds.

See the [verification report](PHASE_07_4_EXTRACTION_SEMANTIC_RELIABILITY_REPORT.md) for the separate historical failure and replay results. The original Phase 7.3 design follows.

## What failed

The reported 4,406-character job failed dynamically while a short job returned eight requirements. The original response, status, finish reason, usage and exact text were unavailable. A request ID alone cannot distinguish transport, schema, quota and validation errors. No live incident was reproduced.

At 60dfed2 the eligible job went in one numbered request. The client read up to 2 MB, with a 20 s socket timeout, two retries, 60 s maximum delay and 90 s retry budget. It had no explicit completion or row budget. In controlled tests HTTP 400 became PROVIDER_FAILURE. A length finish, bad JSON and rejection of every row converged on INVALID_PROVIDER_RESPONSE. This confirms lost diagnostic detail. Truncation, rejected structured generation, quota, network and grounding failures remain hypotheses for the incident.

Input tokens are pieces of instructions, schema and job text. Output tokens represent generated material. Reasoning models can also spend tokens working through the problem. Many repeated JSON keys and skill groups can make the output much longer than the input. A length stop can leave a JSON object incomplete. A character count cannot establish a token limit failure.

[Groq's 20B model card](https://console.groq.com/docs/model/openai/gpt-oss-20b) lists 131,072 context tokens and up to 65,536 completion tokens. [Strict structured outputs](https://console.groq.com/docs/structured-outputs) constrain JSON shape using required fields, nullable unknowns and closed objects. They cannot establish factual accuracy. See [reasoning](https://console.groq.com/docs/reasoning) and [API parameters](https://console.groq.com/docs/api-reference) for generation controls. Account quotas vary. No hidden token breakdown is inferred here.

## Processing

1. Keep global line IDs, character offsets and section or inline priorities while excluding ineligible lines. Offsets index the exact job string passed to extraction, from start inclusive to end exclusive. Filtering may miss useful text. Never send a resume to this extractor.
2. Plan serial batches around paragraphs and headings. Keep contiguous hanging conjunctions together. Target 22 units (lines plus separators) and cap each batch at 1,800 characters including newlines. Units estimate output complexity. An indivisible overlong line remains explicitly unprocessed.
3. Limit the job to 16 chunks, 18 attempts including two retries, 30 s aggregate retry wait, 150 s deadline and 200 provider rows. Requests allow 4,096 completion tokens and a 500,000 byte response. The deadline limits scheduling and socket waits. It cannot forcibly terminate a blocked system call. Quota exhaustion can defer remaining work. Only a length finish splits the affected batch into smaller intact groups when possible.
4. Check schema, line membership, exact terms or allowed aliases, duration, proficiency, category and relationship against the source. Zero as the lower bound in 0–2 years is meaningful. A degree, graduate eligibility and actual work tenure are different. Examples do not independently impose every listed technology. Cross-line logic remains limited by single-line validation.
5. Merge by sorted normalized skills, SINGLE / ANY_OF / ALL_OF, duration and proficiency. A choice stays one group. Keep distinct references, assign IDs in source order, use REQUIRED before PREFERRED before UNSPECIFIED and warn on opposing priorities or categories. First category wins. IDs are scoped to one result.

## Reading a report

LIMITED_VOCABULARY covers 15 curated skills. ALL_PLANNED_SECTIONS_PROCESSED describes execution only. REVIEW_RECOMMENDED flags eligible statements without accepted references. Those may include harmless prose. PARTIAL_EXTRACTION retains grounded rows while surfacing rejected rows or failed, deferred or unprocessed lines. An empty response can also require review. Dynamic errors propagate when processing fails without usable rows. Auto can explicitly fall back to curated. A partial result is never silently completed with curated rows.

Check metadata.extraction for method, fallback, provider, model, status, sections (eligible line ID to state), uncovered_lines, accepted, rejected, duplicates, chunks, requests, retries, corrective splits, deferrals, usage and diagnostics. Missing usage is unknown. Inadequate flags empty, soft/other-only or sparse outputs with at most two items and six or more uncovered lines. This heuristic cannot detect every omission on a covered line.

Start with the request ID and code. PROVIDER_CONFIGURATION and PROVIDER_AUTHENTICATION_FAILED require server configuration review. RATE_LIMIT needs quota recovery. PROVIDER_TIMEOUT or PROVIDER_UNAVAILABLE may warrant a later retry. PROVIDER_OUTPUT_TRUNCATED, PROVIDER_INVALID_JSON, PROVIDER_SCHEMA_REJECTED, REQUIREMENT_GROUNDING_REJECTED and EXTRACTION_LIMIT_EXCEEDED call for reviewing the affected range and retrying smaller coherent sections. Keep original priorities. Do not paste private content into logs. A retry creates a new report.
