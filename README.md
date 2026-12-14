# CareerLens

CareerLens retrieves resume statements relevant to job requirements and shows their section and project or work source. A similarity label describes one retrieved statement. It cannot establish proficiency or determine whether a candidate lacks a skill.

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

The vocabulary contains 15 skills. Priority depends on colon headings. PDF layout, bullet continuation and short statements can affect attribution. DOCX reads paragraphs only. Scans require external text extraction. Dynamic extraction uses single-line sources and requires live evaluation. Calibration, hybrid matching, scoring, recommendations and user interfaces remain future work.

## Phase 3.1 verification

[Offline results and per-job analysis](docs/PHASE_03_1_LIVE_VERIFICATION_REPORT.md). Live Groq verification is pending. Use only synthetic jobs for verification. In a PowerShell session with GROQ_API_KEY already configured, run the following from the project root. A skipped test is insufficient to start the benchmark.

```powershell
if ([string]::IsNullOrWhiteSpace($env:GROQ_API_KEY)) { throw 'Configure GROQ_API_KEY first' }
$env:CAREERLENS_LIVE='1'
try {
    .\.venv\Scripts\python.exe -m pytest -q tests/test_provider.py -k live_synthetic -rs --durations=1
    if ($LASTEXITCODE) { throw 'Inspect the smoke test before benchmarking' }
} finally { Remove-Item Env:CAREERLENS_LIVE }
# After confirming one passed, run once
.\.venv\Scripts\python.exe -m src.evaluate --mode dynamic
```

Inspect statuses and jobs for latency, rejection reasons, missing groups, returned token counts when available and any partial or failed jobs. Compare grounding_accuracy on matched groups with valid_source_rate on every prediction. The CLI defaults to curated.

## Phase 3 extraction

- `curated` is the default and preserves the 15-skill Phase 2 parser. No extraction key is needed.
- `dynamic` sends eligible job lines to Groq and fails explicitly on missing credentials, provider errors or entirely invalid output.
- `auto` tries dynamic extraction and reports curated fallback and its reason. A valid empty list is a successful extraction. Partial rejection generates warnings.

Use a de-identified job document you are permitted to send externally. Check the job path before enabling either external mode. Resume text and embeddings stay local. Line filtering cannot identify every personal detail. The CLI and exported JSON can contain private data.

Create a key in the [Groq console](https://console.groq.com/keys). Supply GROQ_API_KEY through a secret manager or a masked PowerShell prompt. The app reads process variables directly and does not load .env files. GROQ_MODEL is optional and must support [strict structured output](https://console.groq.com/docs/structured-outputs).

```powershell
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Groq key' -AsSecureString)).Password
$env:GROQ_MODEL = 'openai/gpt-oss-20b'
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --extraction-mode dynamic
python -m src.cli --resume data/sample_resumes/ai_ml.pdf --job data/sample_job_descriptions/sample_job.txt --extraction-mode auto --format json
# Offline extraction benchmark
python -m src.evaluate --mode curated
# Optional live synthetic benchmark and smoke test use provider quota
python -m src.evaluate --mode dynamic
$env:CAREERLENS_LIVE='1'
python -m pytest -q tests/test_provider.py -k live_synthetic
Remove-Item Env:CAREERLENS_LIVE, Env:GROQ_API_KEY
```

For programmatic use pass `config=AnalysisConfig(extraction_mode="auto")` to either analysis function. An optional `provider=` implements the protocol in src/provider.py. For job-only use call `src.extraction.extract_job(job_text, mode="curated")` to receive requirements and extraction metadata.

Inspect `metadata.extraction` for requested_mode, method, provider, model, fallback, fallback_reason, warnings, by_priority, by_category and elapsed_ms. Each requirement adds category, duration, proficiency, skills, relationship, method, sources and limitation. Source offsets are zero-based and end-exclusive. Dynamic groups use one semantic query per group. Inspect the original sources before interpreting similar evidence.

See the [Phase 3 report](docs/PHASE_03_IMPLEMENTATION_REPORT.md) for annotation rules, benchmark denominators and known limitations.
