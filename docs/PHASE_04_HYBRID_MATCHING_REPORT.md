# Phase 4 • Hybrid evidence matching

14 December 2026. Local CPU verification with cached all-MiniLM-L6-v2. No overall score.

## Phase 3 closure and baseline

At f801468 the two Groq checkpoint identities matched the archived model, mode, prompt, format, dataset and code digests. Read-only local replay of stored rows reproduced development precision / recall / F1 of 97.73% each (43/44 correct) and holdout 92.86% / 86.67% / 89.66% (13 correct of 14 predictions, 15 expected). Combined precision was 96.55%, recall 94.92% and F1 95.73%. All 20 calls completed including one partial holdout result. No rate limits or retries. See the [closure record](PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md) committed at a80b67d for the full fingerprints and limitations. This was a replay of previous live results, with no new Groq requests. Later schema changes affect checkpoint compatibility. Both original checkpoint hashes stayed unchanged.

Before Phase 4, 139 offline tests passed with two skips in 21.19 s. The separate MiniLM sample passed in 43.89 s. The legacy service queried each whole group, ranked solely by cosine and could retrieve a denial or a similar technology. It offered no evidence sufficiency, individual member or constraint decisions.

## Pipeline and result contract

`analyze_documents` and `analyze_texts` use the same cleaning, evidence attribution, extraction and model lifecycle. Semantic remains the default with 0.35 minimum, 0.40 moderate, 0.65 strong and K=3. No existing extraction model or prompt changed. Hybrid additionally keeps short project and section statements and recognizes training headings. Deduplication includes evidence text, section, source type and title. One local encoder batch covers unique member queries, another covers unique records. No persistent document embedding cache.

- `exact_matching.py` escapes punctuation, checks token boundaries and matches multiword whitespace or hyphen variants. Case-insensitive full terms are the default. C, R and Go require technical context or a list. JavaScript cannot count for Java, NoSQL for SQL, or React Native for React. The local equivalent pairs are Postgres/PostgreSQL, Amazon Web Services/AWS, exploratory data analysis/EDA and continuous integration/CI. No parent platform implies a credential.
- `hybrid_matching.py` takes the union of direct matches and cosines at or above hybrid_min_similarity. A record appears once per member. EXACT and ALIAS denote lexical-only hits, HYBRID adds a passing cosine, SEMANTIC has no lexical hit. Individual hits identify aliases and carry the exact surface and half-open offsets within the evidence statement.
- Sort direct evidence first, then quality in the order below, then prefer projects, experience and qualification sections equally, then descending raw cosine and stable evidence ID. Retain top_k per member. No numerical evidence weights. An exact denial can be useful to review but cannot supply support. Results may miss contrary evidence outside K.
- `RequirementResult` retains semantic `matches`. In hybrid mode it holds `members`, `outcome` and `explanation` with an empty legacy matches list. `MemberMatchResult` contains evidence_quality, candidates, qualifications under constraints and a decision. `EvidenceCandidate` references E1, E2 etc. by one-based position in the shared evidence array. Follow that reference for statement, section, source type and title. `EvidenceAssessment` supplies quality, reason and explanation. `QualificationAssessment` carries kind, target, status, observed wording and evidence reference. Metadata records matching mode and candidate count across members.

## Reading evidence

These rules describe claims. They cannot verify their truth. `evidence_quality.py` examines local clauses split at punctuation and contrast cues. It looks for denials before the term or immediately following it, then limited exposure and indirect attribution. "Experienced in Python but not Java" is contextual for Python and negated for Java. A development error showed that machine learning had triggered the training cue. Technical phrases like machine learning are now excluded from that cue. Conflicting repeated mentions require review.

| Level | Interpretation |
|---|---|
| DEMONSTRATED | Named application with an action and context, or an explicit credential award |
| CONTEXTUAL | Related context without adequate direct attribution, including a system or team claim |
| MENTION_ONLY | List or unsupported name |
| LEARNING_OR_FAMILIARITY | Training, study, interest or limited exposure |
| NEGATED | Denial or exclusion scoped to the term |
| INSUFFICIENT | Vague, mixed or solely semantic evidence |

A skills list does not establish use. Internships and projects can demonstrate practical application just like employment. Qualifications are evaluated as credentials even when recorded under education. Soft skills, duties and domain knowledge receive a manual-review outcome. This deliberately conservative policy can withhold support for well-described duties.

`qualifications.py` compares explicitly linked year/month claims against minimum durations. No date arithmetic, summation or inference from unrelated tenure. Ranges and ambiguous wording can remain unverified. Proficiency requires the named level adjacent to the term. An unverified level leaves practical technology evidence visible. Education distinguishes COMPLETED, ONGOING, UNKNOWN and missing evidence. Certification needs credential-specific lexical evidence and an explicit award cue. These are heuristics, not credential verification. Contradictory or unmet constraints produce NOT_ASSESSABLE.

SINGLE evaluates the named member and can fall back to its text. Explicit duration evidence meeting the threshold can support a duration claim. Otherwise demonstration is needed for support after constraints. Positive mentions without demonstration, including contextual and learning claims, roll up to MENTION_ONLY. NO_EVIDENCE_RETRIEVED means no affirmative support under this configuration, including cases with a denial or only semantic neighbors. It does not imply a missing skill. ANY_OF needs one supported option. ALL_OF needs every member, with some support producing PARTIALLY_SUPPORTED. Without supported members, review takes precedence over mentions, then no evidence. Incomplete logical groups are NOT_ASSESSABLE. No splitting is inferred from a flat phrase. The curated vocabulary still produces independent singles.

## Benchmark and calibration

The fixtures `tests/evidence_matching_dev.json` and `tests/evidence_matching_holdout.json` were labeled before execution. Development has 32 synthetic cases and 38 members, holdout 14 and 16. Each case contains four structured statements with local IDs and expected member, group, quality and applicable constraint labels. Domains include data, backend, frontend, ML, cloud, DevOps, QA and graduate work. Relevant means informative about the member, including denials and limited familiarity. Nonrelevant returns have insufficient support. Paraphrases can be relevant even without a direct name. Human-review cases can have the right outcome despite a retrieval miss. Some distractors repeat. This tests matching on structured inputs, not full document parsing, extraction or production distribution.

For comparability both retrieval methods query each member against the same evidence. The product's legacy semantic mode continues to query whole requirements. Precision@3 uses all 3 slots per member, including unused slots. Returned precision uses actual returns. False retrieval rate is the fraction of returned records outside the relevant set. Recall is micro hits over labeled relevant pairs. Coverage, reciprocal rank and average precision use members with at least one relevant statement. AP sums precision at relevant ranks up to K and divides by all relevant records. Quality uses all retrieved pairs only. Macro F1 averages classes with either predictions or labels. Member and group outcomes use all members and cases. Constraint accuracy uses explicitly annotated constraints. Undefined denominators give null.

Development sweep used cached MiniLM and fixed ranking, K=3. Direct terms remain eligible at every threshold.

| Hybrid cutoff | Hits / returned | Returned precision | Recall | MRR |
|---|---:|---:|---:|---:|
| .25 | 32/50 | 64.00% | 96.97% | .9655 |
| .35 | 32/36 | 88.89% | 96.97% | .9655 |
| **.45** | **32/34** | **94.12%** | **96.97%** | **.9655** |
| .55 | 31/31 | 100% | 93.94% | .9310 |
| .65 | 31/31 | 100% | 93.94% | .9310 |

Chose .45 for the best returned precision among settings retaining 32 hits. .55 lost the paraphrased database duty. Ranking remained categorical. The threshold and rules were frozen before the first holdout execution. Neither threshold is universally calibrated.

## Final measured results

| Split / mode | Hits / returns / relevant | P@3 | Returned P | R@3 | MRR | MAP@3 | Coverage | False retrieval |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Development semantic | 31/35/33 | .2719 | .8857 | .9394 | .9138 | .9138 | .9310 | .1143 |
| Development hybrid | 32/34/33 | .2807 | .9412 | .9697 | .9655 | .9655 | .9655 | .0588 |
| Holdout semantic | 15/17/16 | .3125 | .8824 | .9375 | .9333 | .9333 | .9333 | .1176 |
| Holdout hybrid | 16/16/16 | .3333 | 1 | 1 | 1 | 1 | 1 | 0 |

| Hybrid assessment | Development | Holdout |
|---|---:|---:|
| Retrieved quality accuracy | 33/34 | 15/16 |
| Macro F1 | .9524 | .8000 |
| Demonstrated precision | 17/17 | 7/7 |
| False demonstration over returned non-demo | 0/17 | 0/9 |
| Member outcome | 38/38 | 16/16 |
| Requirement outcome | 32/32 | 14/14 |
| SINGLE / ALL_OF / ANY_OF | 26/26, 4/4, 2/2 | 12/12, 1/1, 1/1 |
| Constraints | 6/6 | 4/4 |

Semantic-only decisions and quality are inapplicable. The diagnostic unsupported-strong rate asks how many retrieved strong cosines (semantic) or demonstrated labels (hybrid) lacked a demonstration annotation. Semantic yielded 11/14 development and 6/7 holdout, hybrid 0/17 and 0/7. These labels have different meanings. A high cosine can accurately retrieve a denial.

Confusion matrices below use true rows and predicted columns in taxonomy order. The final columns show precision / recall. The evaluator returns full per-class F1 and counts.

| True class | Development counts | P / R | Holdout counts | P / R |
|---|---|---|---|---|
| Demonstrated | 17 0 0 0 0 0 | 1 / 1 | 7 0 0 0 0 0 | 1 / 1 |
| Contextual | 0 3 0 0 0 1 | 1 / .75 | 0 2 0 0 0 1 | 1 / .667 |
| Mention | 0 0 5 0 0 0 | 1 / 1 | 0 0 1 0 0 0 | 1 / 1 |
| Learning | 0 0 0 2 0 0 | 1 / 1 | 0 0 0 3 0 0 | 1 / 1 |
| Negated | 0 0 0 0 3 0 | 1 / 1 | 0 0 0 0 2 0 | 1 / 1 |
| Insufficient | 0 0 0 0 0 3 | .75 / 1 | 0 0 0 0 0 0 | 0 / undefined |

Development hybrid missed a communication paraphrase and returned React Native for React and generic AWS for a credential as semantic-only candidates. Neither received support. Semantic baseline also missed EDA and retrieved JavaScript for Java and R&D for R. Holdout semantic missed Go and added unrelated C++ and client-order records. On each split the hybrid quality error was a contextual paraphrase rated insufficient (database backups and customer complaints respectively). Manual review was still correct for these duties.

| Timing in ms | Model initialization | Matching | Total evaluation |
|---|---:|---:|---:|
| Development semantic | 4902.34 | 710.91 | 5616.42 |
| Development hybrid | .01 | 666.35 | 670.13 |
| Holdout semantic | .01 | 269.94 | 271.96 |
| Holdout hybrid | .00 | 270.28 | 272.24 |

A single sequential Python process used three Torch threads. Only the first run loaded cached weights. Total includes fixture loading, model initialization, matching and diagnostics. No resume parsing or provider timing. Cold and warm totals do not establish a speedup.

## Reproduction and illustration

Use the [README commands](../README.md) for `python -m src.evaluate_matching` with each dataset and mode, `--sweep` on hybrid development only and `python -m src.cli ... --matching-mode hybrid`. The final runs called the same evaluator directly to reuse weights. Selected lines from the real synthetic text-service report follow.

```
Requirements: 2 | Evidence: 2 | Unique: 2 | Matches: 3
Matching: hybrid
Extraction: curated -> curated | Fallback: False

=== REQUIRED ===
python [TECHNICAL_SKILL, SINGLE]
  Source (REQUIRED): Required: Python and SQL
  SUPPORTED - Direct application or explicit qualification claimed.
  python: SUPPORTED - Direct application or explicit qualification claimed.
    E2 HYBRID cosine 0.4560 DEMONSTRATED [projects Sales pipeline]
      Built Python pipelines for invoice analysis.
      An action describes application of the named term.
    E1 HYBRID cosine 0.5028 MENTION_ONLY [skills ]
      SQL, Python, Excel
      Listed skill without application evidence.
sql [TECHNICAL_SKILL, SINGLE]
  Source (REQUIRED): Required: Python and SQL
  MENTION_ONLY - Related mention without sufficient application evidence.
  sql: MENTION_ONLY - Related mention without sufficient application evidence.
    E1 HYBRID cosine 0.6121 MENTION_ONLY [skills ]
      SQL, Python, Excel
      Listed skill without application evidence.

=== PREFERRED ===

=== UNSPECIFIED ===
```

The project outranks the higher-cosine list. Controlled group examples also gave PARTIALLY_SUPPORTED for Python AND SQL with only Python use, and SUPPORTED for Tableau OR Power BI through Power BI.

## Verification and next work

`python -m pytest -q --tb=short` passed 205, failed 0, skipped two opt-ins in 3.54 s. With CAREERLENS_INTEGRATION=1 and offline Hub mode, `python -m pytest -q -m integration --tb=short` passed one, failed zero, deselected 206 in 11.09 s. The Phase 2 regression preserves 10 requirements, 43 raw and 42 unique records, 17 matches and their ranks and scores. No new Groq requests. Tests exercise job-only provider calls and local fake encoders. Exports and terminal reports remain sensitive. The new fixtures contain synthetic content only.

The development goals passed on these examples, including zero tested false lexical equivalences, false demonstrations of explicit denials and unsupported credential or duration inferences. Harder multi-clause denials, ambiguous initials, long qualifications, third-party actions, repeated headings and chronology remain risks. Aggregation cannot repair missing extraction members. Review-only outcomes and repeated easy negatives limit interpretation of perfect group accuracy. Before Phase 5 scoring, expand independent negative cases and full-document tests, review abstentions with human annotators and retain uncertainty separately from gaps. No score or ranking of candidates is implemented.
