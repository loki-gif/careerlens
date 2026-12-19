# Phase 8.3.1 | Final evidence assessment and PDF corrections

## Scope and checkpoints

Clean master at 11d38dda4d1c1f58ea49ba71e8cbb7d96f12a946, zero remotes. The initial run passed 654 offline tests with three skips, two cached MiniLM tests and 47 frontend tests. Commit 033aa73 freezes scripts/fixtures831.py and scripts/evaluate831.py on unchanged production code. Commit 875faee covers parsing and attribution. Commit 71d5387 covers matching, qualifications, gap explanations and the qualification display. The final checkpoint adds the isolated historical replay, browser workflow and documentation. No live evaluation or Phase 9 work.

## Document investigation

No LaTeX engine was available on PATH. The original fictional, two-page Helvetica/WinAnsi PDF uses dense lines, Unicode punctuation, explicit line advances, positioned TJ runs and a cross-page hyphen. This approximates typeset layout. It does not establish the cause in a private file. The fixture uses uniform negative offsets within selected text runs, without a real justification algorithm. scripts/fixtures831.py records fragment boundaries with vertical bars. Inspect outputs/phase831/parsing/{baseline,current}.json for conventional decoder text, layout extraction, the spacing pass, normalized lines and source records.

Both decoder modes collapsed gaps of 90 text units. The older visitor excluded those gaps and rejected mixed text runs. The new branch requires positioning, plausible adjacent word shapes and one unambiguous literal occurrence. It restores relational and NoSQL databases, and analytical workflows, Application Security, Role-Based Access Control (RBAC), Session Management and Argon2id Password. Plain concatenations without positions remain untouched. Kerning can still look like word spacing.

The cleaner preserved line-end hyphens for unknown suffixes. It now checks the reconstructed whole word against four reviewed forms only at a physical break. Engi-neering, De-bezium, statis-tical and prepa-ration recover there. An already flattened hyphen cannot reliably be identified. Kafka-compatible and technical punctuation survive. The hybrid comma rule alone missed Data Manipulation, Logging (WAL) and (BFF) Architecture. Selected phrase and acronym continuations now respect section, category, bullet and contact boundaries. Open prepositions join the summary and degree. Title parsing previously reset on each unprefixed subtitle. Orbit Relay now owns the hackathon bullets and Beacon for Regional Alerts spans two lines. Recognized subtitles stay in the parser record. The public schema still exposes the principal title.

| Frozen document check | Original | Corrected |
|---|---:|---:|
| Technical strings present | 13/13 | 13/13 |
| Spacing phrases present | 0/5 | 5/5 |
| Repaired wrap probes | 0/4 | 4/4 |
| Exact annotated statements | 0/5 | 5/5 |
| Skills subset | 0/3 | 3/3 |
| Summary and education subset | 0/2 | 2/2 |
| Project bullet prefix with expected title | 0/8 | 8/8 |
| Duplicate full records before deduplication | 0/21 | 0/16 |

The five fewer records reflect joined fragments. Project attribution is a separate prefix and title check. No independent document holdout or arbitrary multi-column reading order claim.

## Retrieval and qualifications

MiniLM all-MiniLM-L6-v2, hybrid minimum 0.45, K=3. Lexical and explicit activity matches compete by quality, section, cosine and stable ID ahead of related and semantic-only results. In the nine-statement Python pool the practical project ranked first at 0.539 ahead of summary 0.840 and list 1.000. No project quota was needed. The support fixture contains no explicit Python project. Inferring it from Flask or machine learning would fabricate support.

RELATED remains insufficient, including Git or Jira on a skills list, GitHub Actions pipelines, PostgreSQL alone for SQL and compatible Redpanda for native Kafka. ACTIVITY requires a narrow whole project or experience claim such as Git branching and merging, ticket resolution in Jira, repository creation or source collaboration, or latency monitoring. No synthetic lexical hit is added. No level follows from a related tool. An initial test exposed an exact repository phrase taking precedence over a qualifying collaboration. Both routes now check the explicit activity. Paraphrases, multiple clauses, additional objects and implied work may still be missed. Guidance retrieval can omit activities without lexical hits.

An isolated skills self-rating can now establish BELOW on an ordered scale (basic/beginner, intermediate, advanced, expert). A standalone Beginner Go rating also has technical context. Training is excluded from that rule. Excellent, hands-on and exposure are not mapped onto this scale. Exact applicable level claims can meet a constraint without independently verifying ability. Reviewing job wording never confirms a candidate claim. The UI and gap explanations distinguish related context, direct evidence without level, absence of affirmative evidence, below-minimum claims and manual eligibility.

| Check | Development before → after | Holdout before → after |
|---|---:|---:|
| Designated relevant ID in top three | 8/8 → 8/8 | 6/8 → 8/8 |
| Leading quality matches annotation | 9/10 → 10/10 | 5/10 → 10/10 |
| Positive lower bound on insufficient cases | 0/4 → 0/4 | 0/4 → 0/4 |
| Explicit level status correct | 3/4 → 4/4 | 2/3 → 3/3 |
| Expected gap phrase or expected empty list | 3/10 → 10/10 | 3/10 → 10/10 |
| All returned IDs in pool range | 10/10 → 10/10 | 10/10 → 10/10 |

Each case has five or nine input records. Many distractors fail retrieval. Recall targets one marked record per relevant case including inspectable context. Range checks are vacuous on empty results. Gap phrases test the intended distinction, not overall explanation quality. A semantic-only statistical learning candidate scored 0.729 and remained insufficient. Both splits were authored together and baseline aggregates were visible during development. This is a frozen regression holdout, not blind external validation. No production accuracy estimate follows.

## Application-support comparison

Identical synthetic inputs before and after yielded seven required, five preferred, zero unspecified. All twelve group outcomes stayed the same.

| Group | Decision and interpretation |
|---|---|
| SQL | Unresolved, contextual claim without excellent level |
| Data modeling, log analysis, Java | Three unresolved groups with no affirmative evidence for the requested skill and level |
| Command-line tools, ticketing systems, Jira | Three groups without affirmative support |
| Scripting alternatives | Mention only, Python summary, list and training retrieved on both runs |
| Spreadsheets and office tools | Unresolved proficiency |
| Code repositories | No direct evidence. Actions automation and a Git mention leave repository work unclear |
| Kafka and Cassandra | Unresolved. Fundamentals plus compatibility do not establish the requested level, Cassandra lacks affirmative evidence |
| Location | Unresolved eligibility for manual confirmation |

Both runs produced seven unresolved, four no evidence, one mention and zero fully supported. Conditional alignment 1.5/11 = 13.6364%, coverage 11/26 = 42.3077%, unresolved weight 15, bounds 1.5/26 to 16.5/26 (5.7692% to 63.4615%). These are synthetic measurements only. The older Phase 8.3 lab replay is a different fixture with explicit applied Python.

No change to evidence-alignment/v1, weights 3/1/1.5 or contextual/list/learning credits 0.5/0.25/0.1. An unresolved single constraint leaves [0,1]. Explicit BELOW gives assessed zero, moving its weight into coverage, shrinking the upper bound and potentially lowering conditional alignment. A met level still uses the evidence credit. An alternative policy distinguishing uncertainty by evidence presence would require a separately approved version.

## Verification

674 offline passes and three skips, two separate cached integrations, 47 frontend passes. The 51 targeted passes are included. Dependency checks, TypeScript, ESLint, build and Git whitespace checks passed. Existing Phase 8.3 canonical/strict F1 remained 99.34/96.69% development and 100/97.50% holdout. The earlier retrieval probes retained 10/10 relevant hits and zero false support on eight negatives. Phase 8.1 and 8.1.1 canonical metrics matched. Taxonomy rebuilt identically. Seven Phase 8.2 comparisons passed including rollback and invalidation. Eight unresolved qualification gaps remained on the older support probe.

The first browser launch conflicted with another Vite process. The isolated runner uses port 5273 with the Vite command lock bypass for this suite only. Edge passed 13 numbered scenarios across ten grouped checks, including local guidance and citations, revisions and the corrected PDF. Twenty screenshots at 375, 768, 1024 and 1440 pixels. Ten axe scans returned empty violation lists. No other browser was verified.

The offline guard recorded zero HTTPS transport calls during replay. The controlled browser disabled Groq and the call log was empty. No private PDF, credentials or generated files were staged. SHA-256 matched all 945 pre-existing output files plus the fixture source. The earlier 791 count predates Phase 8.3 outputs. Live Groq is deferred. Phase 9 remains unstarted.

## PowerShell reproduction

Run from the project root with installed dependencies and cached MiniLM. Preserve the existing baseline. If reproducing both stages from scratch, use the separate export below. It does not require switching the working tree.

~~~powershell
$p = (Resolve-Path .venv/Scripts/python.exe).Path
$env:HF_HUB_OFFLINE='1'
$env:CAREERLENS_LIVE='0'
$env:PYTHONUTF8='1'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:CAREERLENS_INTEGRATION -ErrorAction SilentlyContinue
& $p -m pip check
& $p -m pytest -q tests/test_parsing831.py tests/test_assessment831.py tests/test_generalization83.py
& $p -m pytest -q
$env:CAREERLENS_INTEGRATION='1'
& $p -m pytest -q -m integration
Remove-Item Env:CAREERLENS_INTEGRATION
& $p -m scripts.evaluate831 current
& $p -m scripts.verify831
& $p -m scripts.browser73 --mode nlp --phase831
Push-Location frontend
npm.cmd test
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build
Pop-Location
git diff --check 11d38dd HEAD
git status -sb
git remote
~~~

For an isolated comparison only, run after setting the same environment and absolute interpreter path. This alternative export procedure was not used for the original measurements. The historical replay additionally needs the original ignored artifacts and source CSV.

~~~powershell
$d = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory $d | Out-Null
foreach ($ref in '033aa73','HEAD') {
  git archive --format=zip -o "$d/$ref.zip" $ref
  Expand-Archive "$d/$ref.zip" "$d/tree" -Force
  Push-Location "$d/tree"
  $stage = if ($ref -eq 'HEAD') {'current'} else {'baseline'}
  & $p -m scripts.evaluate831 $stage
  Pop-Location
}
~~~

Inspect outputs/phase831 under the selected root. Baseline contains hashes, documents and parsing contain PDF traces, retrieval and qualifications contain per-case decisions, comparisons contains both support analyses, reports contains counts, diagnostics contains integrity checks, replay83 isolates earlier suites and screenshots contains controlled UI captures.
