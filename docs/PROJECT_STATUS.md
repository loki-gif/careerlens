# CareerLens status • 14 December 2026

## Phase 5 completed

Optional local hybrid scoring, qualification-aware bounds, weighted assessment coverage, evidence references and prioritized review items are available via `--matching-mode hybrid --scoring`. Semantic remains the default. See the [implementation report](PHASE_05_SCORING_AND_GAP_ANALYSIS_REPORT.md) and [dataset plan](DATASET_EVALUATION_PLAN.md).

### Verified in Phase 5

269 offline passes and two opt-in skips. The separate cached MiniLM regression passed. Phase 4 metrics reproduced. On 32 development and 15 holdout synthetic assessments all arithmetic agreed within 1e-12 and gap F1 was 1 on both. Real MiniLM on 13 synthetic document pairs in three formats gave 36/39 full agreements. Both duration cases used simulated job extraction.

### Pending work and risks

The curated cloud case omits Kubernetes in all formats. Verify extraction scope before using alignment. Policy weights are heuristic. Top-K can hide conflicts. Obtain independent labels, expand layout and omission tests, and validate safe abstention before Phase 6 grounded guidance. No generation, ranking or training is implemented.

## Phase 4 completed (historical)

Local hybrid retrieval is optional. Semantic remains the default. Hybrid evaluates individual members, exact terms and aliases, evidence claims, explicit qualifications and logical groups. No overall score. See the [Phase 4 report](PHASE_04_HYBRID_MATCHING_REPORT.md) and [README](../README.md).

## Verified

205 offline tests passed with two opt-in skips. The separate cached MiniLM regression passed. Hybrid recall@3 was 96.97% on 32 synthetic development cases and 100% on 14 holdout cases. Quality accuracy was 33/34 and 15/16 on retrieved pairs. All group outcomes matched labels. The 0.45 hybrid cutoff was selected on development only.

## Risks and next work

These small structured fixtures do not evaluate full resume parsing or establish production accuracy. Duty paraphrases, mixed clauses, qualifications and extraction omissions need review. Phase 5 added synthetic file tests. Independent document review remains pending. Keep uncertain cases reviewable.

## Phase 3 closed

Replayed both live synthetic checkpoints against f801468 and verified all identity fields locally. Groq extracted 43/44 correct groups on development and 13/15 on holdout, with combined micro F1 95.73%. No rate limits across 20 jobs. See the [Phase 3.2 report](PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md) for original fingerprints. SQL capabilities, Swift AND Kotlin, Advanced DAX, unfamiliar categories and wrapped statements remain limitations. These small synthetic datasets do not establish generalization.

Baseline 139 offline tests and the cached MiniLM regression passed. Preserve semantic defaults and keep resume matching local.
