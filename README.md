# CareerLens

## Phase 11.2 | Run locally with Docker Desktop

With Docker Desktop running Linux containers on x86-64, run these commands from the project root.

```powershell
docker compose up --build -d
docker compose ps
```

Wait for both services to become healthy and open [CareerLens](http://127.0.0.1:8080/). Only the frontend is published. The backend uses an internal network and packaged MiniLM. No key or host Python or Node installation is required for application use. Initial build needs network access. Run docker compose down to stop this local deployment and discard temporary sessions.

[Docker deployment guide](docs/DOCKER_DEPLOYMENT_GUIDE.md) · [Verification and limitations](docs/PHASE_11_2_DOCKER_CONTAINERIZATION_REPORT.md). Native development remains available below. Keep this application private to your workstation.

## Phase 11.1 | Local security and reliability

Use a single loopback backend. Sessions expire after 15 minutes by default. Keep analysis links and downloaded files private. Public hosting remains blocked. [Windows startup and configuration](docs/DEPLOYMENT_READINESS.md) · [Security and privacy](docs/SECURITY_AND_PRIVACY.md) · [Verification report](docs/PHASE_11_1_SECURITY_AND_RELIABILITY_REPORT.md). Use the Phase 11.1 harness to preserve historical results.

## Phase 10 | Review and download

Start with local analysis, check coverage and review requirements before sharing. Choose **Alignment PDF** or generate a **Learning Roadmap** and download its PDF. Evidence, source excerpts, recommendation details and study notes are opt-in. Reports remain on your device. Update the API environment with `python -m pip install -r requirements-api.txt`.

[Walkthrough](docs/USER_WORKFLOW_GUIDE.md) · [PDF options](docs/PDF_REPORT_GENERATION_GUIDE.md) · [Design](docs/CAREERLENS_DESIGN_SYSTEM.md) · [Results and commands](docs/PHASE_10_UI_UX_AND_REPORT_EXPORT_REPORT.md)

## Phase 9 | Learning Roadmap

Run an analysis, optionally review requirements, then open **Learning Roadmap** and select **Generate roadmap**. Choose weekly capacity, duration, focus and optional project work. All exercises are local. Progress is self-reported and separate from alignment. Export the plan before revision or expiry (default 15 minutes).

[User guide](docs/ROADMAP_USER_GUIDE.md) · [Architecture](docs/LEARNING_ROADMAP_ARCHITECTURE.md) · [Catalog](docs/LEARNING_KNOWLEDGE_BASE_GUIDE.md) · [Evaluation](docs/PHASE_09_PERSONALIZED_LEARNING_ROADMAP_REPORT.md)

## Phase 8.3.1 | Evidence and PDF corrections

See the [offline reliability report](docs/PHASE_08_3_1_EVIDENCE_AND_PARSING_RELIABILITY_REPORT.md) for the synthetic comparison and reproduction commands. Inspect the original activity behind a competency. A tool name alone leaves practical use unresolved. Reviewing the job description cannot verify a candidate's proficiency.

## Phase 8.3 | Local reliability

Prefer **Local NLP** to inspect generic competencies, named alternatives, priority and uncertain statements offline. Review related evidence separately from direct claims. See the [Phase 8.3 measurements](docs/PHASE_08_3_REAL_WORLD_GENERALIZATION_REPORT.md), [job interpretation](docs/REAL_WORLD_REQUIREMENT_INTERPRETATION_GUIDE.md), [document parsing](docs/RESUME_PARSING_AND_NORMALIZATION_GUIDE.md) and [retrieval](docs/EVIDENCE_RETRIEVAL_AND_RELATED_CONCEPTS_GUIDE.md). The 40-job suite uses synthetic descriptions and one supplied development job. Live Groq remains deferred.

## Phase 8.2 | Review and recalculate

Open **Review requirements** after analysis. Check sources, correct priorities or groups, and explicitly apply a draft. Each revision reuses the same resume evidence. An alignment change can reflect a change to the job scope alone. Old advice and preview permission expire on apply. The original extraction remains available in the review and JSON export.

[User guide](docs/REQUIREMENT_REVIEW_GUIDE.md) · [Lifecycle and privacy diagrams](docs/RECOMPUTATION_AND_REVISION_ARCHITECTURE.md) · [Verification and reproduction](docs/PHASE_08_2_HUMAN_IN_THE_LOOP_REQUIREMENT_REVIEW_REPORT.md)

The remaining Phase 8.1.1 live Groq evaluation is deferred by decision. Keep Local NLP recommended.

## Phase 8.1.1 | Hybrid validation and reliability

Prefer **Local NLP** for private processing. The compatibility default remains curated. On 15 development jobs local F1 reached 91.02% and on six new synthetic holdout jobs it reached 86.27%. The initial live hybrid run recovered one extra group, with one partial case and a failed dynamic smoke. [Results and bounded recovery](docs/PHASE_08_1_1_LIVE_HYBRID_VALIDATION_REPORT.md).

Run `python -m scripts.evaluate811 freeze` and `python -m scripts.evaluate811 current` for the current benchmark. Use checkpoint 701552f in a separate checkout to reproduce the older Phase 8.1 commands below. Frozen historical results are tied to the original code.

## Phase 8.1 | Local NLP and optional enrichment

Use **Local NLP** for source-aware extraction with the bundled taxonomy and no job provider. **Hybrid NLP + AI** can request help on selected unknowns only with permission. Curated remains the default. External recommendations require independent permission. Review the reported scope before interpreting alignment.

```powershell
python -m scripts.build_taxonomy
python -m scripts.evaluate81 freeze
python -m scripts.evaluate81 development
python -m scripts.evaluate81 holdout
```

[Measured results and setup](docs/PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md) · [Taxonomy and license](docs/SKILL_TAXONOMY_GUIDE.md) · [Parser](docs/LOCAL_NLP_ARCHITECTURE.md) · [CLI and permissions](docs/HYBRID_EXTRACTION_GUIDE.md)

Local group F1 was 80.26% on development and 94.17% on a new synthetic holdout. Holdout category agreement was 79.31%. Live hybrid quality is pending. Earlier live results below refer to historical code. Use the matching revision for historical replay.

## Phase 7.4 | Implemented and live evaluated

[Semantic reliability report](docs/PHASE_07_4_EXTRACTION_SEMANTIC_RELIABILITY_REPORT.md) · [Run and replay](docs/FULL_STACK_TESTING_GUIDE.md)

Run `python -m scripts.evaluate74 --report-only` to rebuild the summary from local checkpoints without provider calls. Live short extraction and the recommendation smoke passed. Long extraction remained partial. Strict F1 rose from 16.33% to 47.06%, while canonical F1 fell from 53.06% to 50.98%. Independent live holdout evaluation is pending.

## Phase 7.3 | Local verification

[Full-stack results](docs/PHASE_07_3_FULL_STACK_VERIFICATION_REPORT.md) · [Run locally](docs/FULL_STACK_TESTING_GUIDE.md) · [Extraction limits](docs/EXTRACTION_RELIABILITY.md) · [Evidence labels](docs/EVIDENCE_QUALITY_GUIDE.md)

Review the extracted job requirements first. Local mode recognizes 15 skills. Dynamic mode processes eligible job statements in bounded requests with permission. Partial reports cover accepted requirements only. External recommendations require separate preview approval. Live provider verification is pending.

## Phase 7.2 browser workspace

Use the [React quickstart](frontend/README.md) to start both local servers. Open http://127.0.0.1:5173 and select a resume plus either a pasted job description or a job file. The local defaults need no provider key. Review alignment alongside coverage, bounds, gaps and the original evidence. Generate recommendations separately. External processing requires explicit consent.

This single-user prototype retains temporary records in memory. Export before expiry and keep downloads private. See [frontend architecture](docs/FRONTEND_ARCHITECTURE.md), [design system](docs/DESIGN_SYSTEM.md) and [Phase 7.2 verification](docs/PHASE_07_2_FRONTEND_IMPLEMENTATION_REPORT.md).

CareerLens retrieves resume statements relevant to job requirements and shows their section and project or work source. A similarity label describes one retrieved statement. It cannot establish proficiency or determine whether a candidate lacks a skill.

## Phase 7.1 local API

Use a trusted single-user Windows computer and one process. From the repository root with the existing virtual environment and cached all-MiniLM-L6-v2 weights, run the following in PowerShell.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -q --disable-pip-version-check -r requirements-api.txt
$env:HF_HUB_OFFLINE='1'
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

For a fresh checkout create the environment with python -m venv .venv and provision model weights before enabling offline mode. Open [Swagger](http://127.0.0.1:8000/docs) or follow the [synthetic PowerShell walkthrough](docs/API_CONTRACT.md). The default path is local. External extraction and external recommendation generation require separate approvals. Never expose this unauthenticated prototype publicly. Analyses expire after 15 minutes by default and disappear on restart. See [architecture](docs/BACKEND_ARCHITECTURE.md), [schema](docs/openapi.json) and [verification](docs/PHASE_07_1_BACKEND_IMPLEMENTATION_REPORT.md).

For tests install requirements-dev.txt in the activated environment. Stop the server before the smoke command, which starts its own instance.

```powershell
python -m pip install -r requirements-dev.txt
$env:CAREERLENS_LIVE='0'
$env:CAREERLENS_INTEGRATION='0'
python -m pytest -q
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration
python -m backend.smoke
```

## Phase 6.1 recommendation validation

Plan-v2 uses a source ID for eligible highlights. CareerLens renders the original statement locally. Conditional recommendations omit the factual field. Inspect `decisions` for the distinction between rejected plans, independently retained guidance, validated plans and transport failures. Review the [stabilization report](docs/PHASE_06_1_LIVE_RAG_STABILIZATION_REPORT.md) and [scenario matrix](docs/PHASE_06_1_ELIGIBILITY.md). The verified plan-v2 live checkpoints delivered 36/40 expected recommendations across three synthetic splits. Development delivery was 14/16, below the 90% target.

```powershell
$env:HF_HUB_OFFLINE='1'
python -m src.evaluate_rag --dataset development --real-model --eligible-only
python -m src.evaluate_rag --dataset holdout --real-model --eligible-only
python -m src.evaluate_rag --dataset new_holdout --real-model --checkpoint outputs/phase61/local-new.json
python -m src.evaluate_rag --dataset new_holdout --real-model --checkpoint outputs/phase61/local-new.json --report-only --summary-output outputs/phase61/local-summary.json --review-output outputs/phase61/local-review.json
```

Use fresh output paths. Old holdout is regression data. Remove --eligible-only for the full controlled adversarial suite. Live benchmarks require --live, --real-model, CAREERLENS_LIVE=1 and GROQ_API_KEY. Report-only replay makes no requests. New defaults use outputs/phase61/ for live checkpoints. Archived plan-v1 files are incompatible by design.

## Phase 6 recommendations

Recommendations default to disabled. After setup run from the repository root with your local files. Hybrid matching and scoring are required.

```powershell
$files = @('--resume','data/sample_resumes/ai_ml.pdf','--job','data/sample_job_descriptions/sample_job.txt')
python -m src.cli @files --matching-mode hybrid --scoring --recommendations rule-based
python -m src.cli @files --matching-mode hybrid --scoring --recommendations auto --format json --output recommendations.json
```

Rule-based selects project-authored guidance locally. Auto without permission falls back to local guidance. Explicit rag abstains if the provider or permission is unavailable. A key alone never authorizes resume transmission. JSON contains private source data. Use a new file under outputs/ for private exports.

**External generation** requires `--recommendations rag` or `auto` together with `--allow-external-resume-context`. This authorizes Groq to receive selected resume statements, evidence IDs, sections and quality, job terms, priority, relationship, qualification constraints, gap and extraction summaries, context ID and guidance. Inspect and de-identify inputs first. Filters cannot guarantee removal of every personal detail. Dynamic or auto job extraction separately sends eligible job lines. Configure GROQ_API_KEY using the masked setup below. GROQ_RAG_MODEL defaults to openai/gpt-oss-20b.

```powershell
# Only for input you have permission to share
python -m src.cli @files --matching-mode hybrid --scoring --extraction-mode dynamic --recommendations rag --allow-external-resume-context
```

For an existing scored result, call `recommend(result, RagConfig("rule-based"))` from src.rag_service and src.rag_config respectively. Or pass `recommendations=RagConfig("rule-based")` to AnalysisConfig. Use `generator=` for a trusted injected provider. Review retrieved E and G references, scope warnings, validation, abstentions and confirmation requirements. Proposed bullets are verbatim existing claims. Scoring covers extracted requirements only.

```powershell
$env:HF_HUB_OFFLINE='1'
python -m src.evaluate_rag --dataset development --real-model
python -m src.evaluate_rag --dataset holdout --real-model --review
```

These use cached MiniLM with controlled plans. Omit --real-model for offline zero-vector tests. The [RAG walkthrough](docs/RAG_ARCHITECTURE.md) and [Phase 6 report](docs/PHASE_06_RAG_IMPLEMENTATION_REPORT.md) describe the safety constraints and explicitly opt-in synthetic live commands.

## Phase 5 evidence alignment

Scoring is local, optional and requires hybrid matching. Semantic mode and unscored hybrid mode remain available. Run from the project root after setup. Use your own local paths when the private sample files are absent.

```powershell
$files = @('--resume','data/sample_resumes/ai_ml.pdf','--job','data/sample_job_descriptions/sample_job.txt')
python -m src.cli @files --matching-mode hybrid --scoring
python -m src.cli @files --matching-mode hybrid --scoring --format json --output alignment_report.json
# Only with an authorized, de-identified job and provider credentials
python -m src.cli @files --matching-mode hybrid --scoring --extraction-mode dynamic
```

Export requires a new file. Keep reports private. To rescore an existing hybrid result, call `src.scoring.score_analysis(result)`. For custom weights pass `AnalysisConfig(matching_mode="hybrid", scoring=True, scoring_policy=ScoringPolicy(required=4))` from `src.config` to either service function.

Read `alignment.assessable_alignment` together with `coverage`, `lower`, `upper`, `contributions` and `gaps`. Values are fractions. A supported preferred item and an unresolved required item can yield conditional alignment 1, coverage 0.25 and bounds 0.25 to 1. All unresolved yields null alignment. Coverage concerns extracted groups only. Curated mode can omit entire qualifications. These heuristic results cannot predict hiring decisions.

```powershell
python -m src.evaluate_scoring --dataset development
python -m src.evaluate_scoring --dataset holdout
python -m src.evaluate_scoring --dataset documents
$env:HF_HUB_OFFLINE='1'
python -m src.evaluate_scoring --dataset documents --real-model
```

The last command requires cached MiniLM. The document benchmark includes a known curated extraction failure across all three formats. See the [scoring report](docs/PHASE_05_SCORING_AND_GAP_ANALYSIS_REPORT.md) and [dataset plan](docs/DATASET_EVALUATION_PLAN.md).

## Setup

Use Python 3.11+ (tested on 3.13). Run from the project root in PowerShell. Skip environment creation if .venv already exists.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

For runtime alone install `requirements.txt`. The first semantic request may download `all-MiniLM-L6-v2`. With cached weights you can set `$env:HF_HUB_OFFLINE='1'`. The last two loaded models are reused in process. Embeddings are computed for each analysis and never persisted by the service.

## Run

```powershell
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --format json --output analysis_result.json
```

Use your own UTF-8 TXT, text PDF or DOCX paths if the local samples are unavailable. Omit `--output` for JSON on stdout. Output files always contain JSON and must be new. Default text mode prints a report even when saving a file. Keep inputs, terminal output and exports private. Summary filtering is partial and exports include all unique evidence. Store private inputs in `data/` and exports in `outputs/`. Ignore rules cannot protect previously tracked files.

```python
from src.analysis_service import analyze_documents, analyze_texts
from src.config import AnalysisConfig

result = analyze_texts("Projects\nTracker\n- Built dashboards with Python.",
                       "Required: Python", config=AnalysisConfig(top_k=2))
payload = result.to_dict()
```

Abbreviated JSON for `analyze_texts("Skills", "Python")` with no usable evidence

```json
{
  "results": [{
    "requirement": {"id": "R1", "text": "python", "priority": "UNSPECIFIED", "source_text": null},
    "matches": []
  }],
  "evidence": [],
  "metadata": {
    "config": {"model_name": "all-MiniLM-L6-v2", "min_similarity": 0.35,
      "moderate_match_threshold": 0.4, "strong_match_threshold": 0.65, "top_k": 3},
    "requirement_count": 1, "evidence_count": 0, "unique_evidence_count": 0,
    "match_count": 0, "warnings": ["No structured resume evidence."]
  }
}
```

Each match includes `evidence`, `section`, `source_type`, `source_title`, `similarity_score` and `classification`. IDs follow extraction order within one analysis. Experimental defaults retrieve up to three statements at cosine similarity >= 0.35. Strong begins at 0.65 and moderate at 0.40. Lower returned scores are weak. Classification precedes rounding. Thresholds are uncalibrated.

## Phase 4 local evidence matching

Semantic matching remains the default. Select hybrid independently of curated, dynamic or auto extraction. Curated extraction plus local cached weights needs no provider or network.

```powershell
$env:HF_HUB_OFFLINE='1'
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --extraction-mode curated --matching-mode hybrid
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --matching-mode hybrid --format json --output analysis_hybrid.json
python -m src.evaluate_matching --dataset development --mode semantic
python -m src.evaluate_matching --dataset development --mode hybrid
python -m src.evaluate_matching --dataset development --mode hybrid --sweep
python -m src.evaluate_matching --dataset holdout --mode semantic
python -m src.evaluate_matching --dataset holdout --mode hybrid
```

```python
from src.analysis_service import analyze_texts
from src.config import AnalysisConfig

analysis = analyze_texts(
    "Projects\nSales pipeline\n- Built Python pipelines for invoice analysis.\nSkills\nSQL, Python, Excel",
    "Required: Python and SQL",
    config=AnalysisConfig(matching_mode="hybrid", top_k=3),
)
for group in analysis.results:
    print(group.requirement.text, group.outcome, group.explanation)
```

Read `metadata.matching_mode`. Semantic groups still use `matches`. Hybrid groups use `members` and each member has `candidates` and `constraints`. Resolve E1 to `evidence[0]`, E2 to `evidence[1]`, etc. Hit offsets are end-exclusive within that statement. Candidate counts include the same record used for different members. Curated extraction retains its flat skill representation. Group logic uses explicit members from structured requirements only.

Hybrid mode retains lexical hits even below the experimental 0.45 semantic cutoff. A cosine value is a retrieval signal. Outcomes describe what statements support, with human review for uncertain qualifications. Add `--scoring` to assess how the supplied evidence aligns with extracted requirements. See the [Phase 4 evaluation and limitations](docs/PHASE_04_HYBRID_MATCHING_REPORT.md).

## Layout and tests

- `src/` contains the CLI, service, schemas, configuration, extractors, matcher and historical scripts.
- `tests/` contains offline tests and an optional sample regression.
- `data/` holds private local samples. `docs/` holds the [implementation report](docs/PHASE_02_IMPLEMENTATION_REPORT.md) and [project status](docs/PROJECT_STATUS.md).

```powershell
python -m pytest -q
# Optional, with both local sample files and cached model
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_INTEGRATION='1'
python -m pytest -q -m integration
Remove-Item Env:CAREERLENS_INTEGRATION
```

## Limits and roadmap

The vocabulary contains 15 skills. Priority depends on colon headings. PDF layout, bullet continuation and short statements can affect attribution. DOCX reads paragraphs only. Scans require external text extraction. Dynamic extraction uses single-line sources. Hybrid evidence assessment is heuristic. Larger independent evaluation and user interfaces remain future work.

## Phase 3.2 paced provider verification

[Resilience report](docs/PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md). The revised live extraction checkpoints at f801468 completed 15/15 and 5/5 jobs. Their summaries were replayed before the Phase 4 schema changes. Keep the original checkpoints unchanged. Choose fresh output names for any new runs. Use synthetic fixtures only. Configure the key as described under Phase 3 extraction. Only use one verification sequence.

```powershell
$py = '.\.venv\Scripts\python.exe'
if ([string]::IsNullOrWhiteSpace($env:GROQ_API_KEY)) { throw 'Configure GROQ_API_KEY first' }
$env:CAREERLENS_LIVE = '1'
try {
    & $py -m pytest -q tests/test_provider.py -k live_synthetic -rs --durations=1
    if ($LASTEXITCODE) { throw 'Check the smoke test before benchmarking' }
} finally { Remove-Item Env:CAREERLENS_LIVE }
```

After confirming **one passed**, start a fresh development run once. Use PowerShell splatting to reuse the settings.

```powershell
$opts = @('--mode','dynamic','--request-delay','8','--max-retries','2','--max-delay','60','--retry-budget','90')
$dev = 'outputs/recheck-dev.checkpoint.json'
& $py -m src.evaluate @opts --output $dev
```

Only after recovery, resume unfinished and failed jobs with the same model and dataset. Use plain `--resume` for unattempted jobs only. Check the saved `summary.reliability` and `summary.diagnostics` after a completed invocation. Each resume recomputes metrics across the entire dataset. Never run concurrent writers against one checkpoint.

```powershell
& $py -m src.evaluate @opts --output $dev --resume --retry-failed
```

When quota permits, evaluate the separate holdout once.

```powershell
& $py -m src.evaluate @opts --dataset holdout --output outputs/recheck-holdout.checkpoint.json
```

The CLI defaults to sequential calls with five seconds between jobs, two retries, a 60-second maximum recovery sleep and a 90-second per-job retry budget. Pacing is independent of this budget. Output paths must be new unless resuming. A changed dataset, model, extraction code or prompt requires a new output. Partial accepted jobs are retained. Overall recall includes missing groups from every failed or deferred job. Conditional metrics use accepted and partial jobs only. Unannotated attributes report null.

Inspect statuses and jobs for latency, rejection reasons, missing groups, returned token counts when available and any partial or failed jobs. Compare grounding_accuracy on matched groups with valid_source_rate on every prediction. The CLI defaults to curated.

## Phase 3 extraction

- `curated` is the default and preserves the 15-skill Phase 2 parser. No extraction key is needed.
- `dynamic` sends eligible job lines to Groq and fails explicitly on missing credentials, provider errors or entirely invalid output.
- `auto` tries dynamic extraction and reports curated fallback and its reason. A valid empty list is a successful extraction. Partial rejection generates warnings.

Use a de-identified job document you are permitted to send externally. Check the job path before enabling either external mode. Job extraction keeps resume text and embeddings local. External recommendations have a separate consent boundary described above. Line filtering cannot identify every personal detail. The CLI and exported JSON can contain private data.

Create a key in the [Groq console](https://console.groq.com/keys). Supply GROQ_API_KEY through a secret manager or a masked PowerShell prompt. The app reads process variables directly and does not load .env files. GROQ_MODEL is optional and must support [strict structured output](https://console.groq.com/docs/structured-outputs).

```powershell
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Groq key' -AsSecureString)).Password
$env:GROQ_MODEL = 'openai/gpt-oss-20b'
# Use the Phase 3.2 verification commands above. After finishing, remove the key.
# Remove-Item Env:GROQ_API_KEY
```

For programmatic use pass `config=AnalysisConfig(extraction_mode="auto")` to either analysis function. An optional `provider=` implements the protocol in src/provider.py. For job-only use call `src.extraction.extract_job(job_text, mode="curated")` to receive requirements and extraction metadata.

Inspect `metadata.extraction` for requested_mode, method, provider, model, fallback, fallback_reason, warnings, by_priority, by_category and elapsed_ms. Each requirement adds category, duration, proficiency, skills, relationship, method, sources and limitation. Source offsets are zero-based and end-exclusive. Dynamic groups use one semantic query per group. Inspect the original sources before interpreting similar evidence.

See the [Phase 3 report](docs/PHASE_03_IMPLEMENTATION_REPORT.md) for annotation rules, benchmark denominators and known limitations.
