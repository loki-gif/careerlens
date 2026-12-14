# CareerLens status • 14 December 2026

## Completed

Phases 1–2 provide local document extraction, attributed evidence, MiniLM retrieval, JSON and CLI. Phase 3 adds optional dynamic job extraction, validated source references and groups, explicit fallback metadata and a synthetic benchmark. Curated remains the default. Local Phase 2 checkpoint `1979352` excludes private data. The Phase 3 checkpoint covers offline verification only.

## Verified

- 97 offline tests passed. Two opt-in tests skipped. The cached MiniLM test passed separately.
- Sample regression preserved 9 required and 1 preferred, 43 raw and 42 unique evidence records and 17 matches.
- Curated exact group matching found 11 of 44 annotations on 15 synthetic jobs. F1 was 36.07%.
- Dynamic behavior was tested using mocks. No Groq key was available. Live results are pending.

## Pending and risks

Verify the provider with approved synthetic input before using external extraction for real jobs. De-identify job documents manually. Line-based extraction can miss wrapped clauses, mixed priorities and nested alternatives. Similarity cannot confirm credentials or requirements being met. No scoring or deployment was introduced. Git on Windows may require the workspace-specific ownership exception in the report.

## Phase 3.1 decision

[Verification report](PHASE_03_1_LIVE_VERIFICATION_REPORT.md). Hold Phase 4 until the live smoke test and benchmark can be reviewed. All 17 curated predictions had valid source offsets. Both alternative groups were missed.

## Next steps

Run the opt-in smoke test and synthetic benchmark from the [README](../README.md). Review rejected and omitted rows, then expand held-out cases. Phase 4 should measure evidence retrieval for individual group members against labeled examples before calibrating thresholds.

See [Phase 3](PHASE_03_IMPLEMENTATION_REPORT.md) and [Phase 2](PHASE_02_IMPLEMENTATION_REPORT.md) for reproducible details.
