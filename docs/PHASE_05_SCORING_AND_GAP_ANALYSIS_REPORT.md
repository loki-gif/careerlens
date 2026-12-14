# Phase 5 • Evidence alignment and gap analysis

## Baseline and regression

Started with clean master at 5b5d068. Reviewed README, status and Phase 2 through 4 reports, service, schemas, extraction, matching, qualification and evaluation code, tests and fixtures. Before changes pytest passed 205 offline cases with 2 opt-in skips. The cached MiniLM integration passed separately with 206 deselected. Reproduced these hybrid metrics before and after implementation using the unchanged matching fixtures and configuration.

| Split | Cases / members | Returned precision | Recall@3 | MRR / MAP@3 | Quality | Group outcome |
|---|---:|---:|---:|---:|---:|---:|
| Development | 32 / 38 | 94.118% | 96.970% | .96552 / .96552 | 97.059% | 100% |
| Holdout | 14 / 16 | 100% | 100% | 1 / 1 | 93.75% | 100% |

The model remains all-MiniLM-L6-v2. Semantic retrieval starts at .35, moderate at .40 and strong at .65. Hybrid retains exact hits and uses .45 for semantic retrieval. Top-K remains 3. The separate Phase 2 semantic regression passed. A local sample hybrid CLI JSON run produced 10 requirements and 44 unique evidence records. Hybrid includes short evidence. These counts have different semantics from the original semantic regression.

## Implementation and policy

The service runs the existing extraction and hybrid matching once. With scoring enabled it passes the completed AnalysisResult to src.scoring.score_analysis. The standalone function also accepts an unscored hybrid result and a policy override. Semantic scoring is rejected. Existing unscored JSON omits the new keys. New structures reference requirement IDs and one-based evidence IDs. Follow results for job sources and evidence for resume statements. The policy consumes no raw resume text, cosine, names, contact details or demographic fields. Evidence quality remains subject to upstream parsing and attribution errors.

The frozen evidence-alignment/v1 policy assigns demonstrated 1, contextual .50, mention .25, learning .10, denied or insufficient 0. Weights are required 3, preferred 1 and unspecified 1.5. These are product assumptions. Positive weights from 1e-6 through 1e6 and fractional credits in [0,1) are configurable. Custom credits can invert evidence ordering, so check sensitivity before adopting overrides. Exact endpoints remain fixed. Only the final member quality contributes. Multiple matching projects provide references without cumulative points. Denials alongside affirmative claims or mixed scopes require review.

Each member exposes technical evidence credit, supporting and reviewed IDs, reasons, explanation, constraints, outcome and endpoints. A met constraint permits the existing evidence credit. It does not turn contextual use into demonstration. COMPLETED counts as met. BELOW fixes credit at zero even if technical evidence is strong. UNKNOWN, ONGOING and UNVERIFIED remain individually visible and require review. No constraint is NOT_APPLICABLE. Unverified qualifications, contradictory claims and manual cases span [0,1] pending clarification, including possible additional supporting evidence. A fixed unmet constraint takes precedence. No years are summed. Generic AWS experience cannot establish a named certificate. A DAX mention leaves advanced proficiency open. Manual outcomes include soft skills and responsibilities.

### Group and aggregate arithmetic

- SINGLE takes the member interval. ALL_OF averages each endpoint independently. ANY_OF takes each maximum independently. One fully supported option closes the group. Ambiguous member sets require review. Each group carries its priority weight once.
- Deduplication uses case-folded whitespace-normalized member sets, the existing alias pairs, category, priority, relationship, duration and proficiency. Original IDs remain linked to their source rows. Conflicting duplicate intervals require manual review. Overlapping terms or simple qualified prefixes generate warnings when retained separately. A single statement can independently evidence SQL and Python. Repetition of Python earns no bonus. Overlap detection cannot resolve arbitrary paraphrases.
- Let W be total group weight and A the sum for groups whose endpoints agree. Assessment coverage is A/W, also computed within each priority. Unresolved weight is the sum of weights outside A. A known zero is assessable. Partial intervals leave the whole group outside A while preserving known endpoint contributions.
- Conditional alignment is the sum of resolved weighted scores divided by A. Each bound sums the corresponding weighted endpoints over every group and divides by W. Absent denominators return null. No intermediate presentation rounding. The bounds describe scenarios for extracted requirements only. They cannot quantify omissions or statistical confidence.
- Example outputs from synthetic inputs follow. Supported preferred Python with unresolved required education yields conditional 100%, coverage 25%, bounds 25–100%. Python supported AND SQL unverified with a preferred Java gap yields conditional 0%, coverage 25%, bounds 37.5–75%. Conditional alignment can lie outside full-weight bounds because its denominator differs. An entirely unverified degree yields null alignment, zero coverage and bounds 0–100%.

### Review items

REQUIRED, PREFERRED and UNSPECIFIED evidence gaps describe a lack of affirmative retrieval. PARTIAL_REQUIREMENT marks incomplete mandatory support. MENTION_WITHOUT_DEMONSTRATION and LIMITED_EXPOSURE distinguish naming from learning. QUALIFICATION_UNVERIFIED, QUALIFICATION_BELOW_REQUIREMENT, CONTRADICTORY_EVIDENCE and MANUAL_REVIEW flag distinct review needs. ALTERNATIVE_SATISFIED is informational. For Tableau OR Power BI a demonstrated Power BI claim suppresses a Tableau gap. Open alternatives are reviewed as options. Review actions are conditional templates. Required issues precede other issues, ordered within tiers by shared group headroom, weight times (1 minus lower endpoint) divided by W. It is the largest potential change to the conservative aggregate if the entire group reaches full support. Never add the headroom of several items from one group.

## Independent arithmetic and gap checks

tests/scoring_dev.json and scoring_holdout.json were specified before execution. Rows give name, synthetic hybrid assessments, expected conditional score, coverage, lower, upper and expected review items. R/P/U are priorities, + means AND, | means OR. D/C/M/L/N/X encode demonstrated, contextual, mentioned, learning, denied and absent. F/Z encode conflicting and repeated claims. Y/B/T are met, below and unverified duration. E/O are completed and ongoing education. V/K are unverified proficiency and certificate. H requires manual review. Mixed cases specify member-local constraints. Review keys use group number, member or dash and the label code in src/evaluate_scoring.py. Fractions preserve hand calculations.

One development annotation was corrected before holdout. The original "many" expectation .65 miscalculated (3 × ((1 + .25 + 1)/3) + .10)/4. The correct value is 47/80. Initial maximum error was .0625. No default was tuned. The holdout labels stayed unchanged. Both splits were authored for this project without independent human adjudication.

| Metric | Development | Holdout |
|---|---:|---:|
| Cases | 32 | 15 |
| Conditional alignment MAE / max | 0 / 0 | 3.70e-18 / 5.55e-17 |
| Coverage MAE / max | 0 / 0 | 0 / 0 |
| Each endpoint MAE / max | 0 / 0 | 3.70e-18 / 5.55e-17 |
| Exact review records | 33/33 | 24/24 |
| Micro precision / recall / F1 | 1 / 1 / 1 | 1 / 1 / 1 |
| Required evidence gaps found | 6/6 | 3/3 |
| Qualification uncertainty found | 7/7 | 7/7 |
| False gaps on satisfied options | 0/2 | 0/1 |

Each error series averages absolute differences over all cases. Two nulls agree, one null incurs error 1. Arithmetic tolerance is 1e-12. Precision divides exact matching records by emitted records and recall divides by expected records, including informational labels. F1 is their harmonic mean. Each of 11 categories had exact record-set agreement in 32/32 and 15/15 cases respectively, including true absences. No reconciliation, range, bounds, repeatability, duplicate row, duplicate candidate, requirement order or candidate order failures occurred across 47 cases. The default single-member progression from no support through demonstration was nondecreasing. These checks operate on fixed assessments. They cannot detect retrieval changes from reordering tied source records.

### Sensitivity on development

One setting varied at a time, leaving all other defaults fixed. The largest conditional change for required weight 2 or 4 was −8.33 or +5 percentage points on "aliases". Preferred weight .5 or 1.5 changed the same case +10.71 or −8.33 points. Mention credit 0 or .5 moved "listed" ±25 points. Contextual .25 or .75 moved "team" and "some" ±25 points. Mixed "weights" moved at most 6.82 points across these changes. Small single-quality sets are sensitive. "exposed" still has a required Rust gap at 10/13 alignment. Six entirely unresolved cases span 100 points. "conditional" spans 75 points and "mixed-all" spans 37.5. Excluding unresolved weight alone would hide this uncertainty. No ranking or policy fitting was performed.

## Complete files

tests/scoring_documents.json specifies 13 independent synthetic pairs, expected terms, one source anchor per resume, major gaps, duration status and conditional alignment. Each pair was rendered to TXT, text PDF and paragraph DOCX in temporary storage. Eleven use curated extraction. Two replay an explicit synthetic provider response through dynamic validation. No live LLM quality is measured. An initial PDF generator used an unavailable writer API. Replacing it with page content replacement allowed all PDF fixtures to run.

With cached MiniLM, 78/78 files reproduced the expected whitespace-separated tokens. Recovered 63/66 expected member names (95.45%). All 39 expected section/title/term anchors were extracted and retrieved. Duration agreement was 6/6 applicable pairs. Exact major gap sets and conditional alignment agreed in 36/39 pairs each (92.31%). Three end-to-end failures reflect one unique cloud job in all formats. Curated extraction omitted Kubernetes and returned Python alone, giving 1 instead of .5 and losing a required gap. No additional scoring, attribution or parsing failure was observed. The three renderings are correlated. The offline test uses zero embeddings to isolate lexical behavior. Layout complexity, scanned documents, provider variability and broader qualification types remain untested by this benchmark.

## Commands and verification

Run in the activated repository environment. Matching and scoring were also run via their evaluate functions with both splits and three Torch threads for cached matching.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pytest -q --tb=short
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration --tb=short
python -m src.evaluate_matching --mode hybrid --dataset development
python -m src.evaluate_matching --mode hybrid --dataset holdout
python -m src.evaluate_scoring --dataset development
python -m src.evaluate_scoring --dataset holdout
python -m src.evaluate_scoring --dataset documents --real-model
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --matching-mode hybrid --scoring --format json
```

Final pytest run passed 269 offline tests with 2 opt-in skips and 1 separate MiniLM integration with 270 deselected. Zero failures. No live provider test was run. The offline Hub warning indicated use of cached weights. The CLI test checks text, JSON and exclusive creation. The sample JSON was inspected in memory without printing resume data.

## Change inventory and readiness

Added scoring_config, scoring, gap_analysis, evaluate_scoring and evaluate_documents modules, three scoring JSON fixtures, test_scoring.py, this report and the [dataset plan](DATASET_EVALUATION_PLAN.md). Updated analysis_service, config, schemas, cli, .gitignore, README and PROJECT_STATUS. No dependencies or existing evaluation annotations changed. Scoring has no provider calls. Dynamic mode still sends eligible job lines only. Reports include sensitive evidence. Store them privately. No external resume transmission was used.

SkillSpan can test job spans and ResumeBench may support approved synthetic layout checks. ESCO and O*NET support terminology. The reviewed vacancy dataset requires rights and privacy review. None supplies complete claim-level scoring supervision. See the linked plan for original sources and conditions.

Phase 6 can prototype retrieval restricted to permitted source IDs and reviewed guidance. Require citations for claims, abstention on conflicts and absent support, explicit privacy boundaries and human review before accepting any text. First add independently annotated omissions and more complex documents. The current heuristics, limited retrieval depth and synthetic tests do not establish hiring effectiveness or production readiness.
