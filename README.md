# CareerLens

CareerLens retrieves resume statements relevant to curated job skills and shows their section and project or work source. A similarity label describes one retrieved statement. It cannot establish proficiency or determine whether a candidate lacks a skill.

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

Example JSON for `analyze_texts("Skills", "Python")` with no usable evidence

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

The vocabulary contains 15 skills. Priority depends on colon headings. PDF layout, bullet continuation and short statements can affect attribution. DOCX reads paragraphs only. Scans require external text extraction. Phase 3 should extract dynamic requirements with source spans and measure priority accuracy. Calibration, hybrid matching, scoring, recommendations and user interfaces remain future work.
