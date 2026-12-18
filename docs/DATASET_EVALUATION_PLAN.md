# External evaluation plan

## Phase 8.1 frozen evaluation

scripts/development81.txt supplements prior benchmarks. scripts/holdout81.txt was frozen before measurement with 20 independently authored synthetic roles. It is now regression material. Run python -m scripts.evaluate81 freeze before holdout. Report-only uses saved case decisions. See [definitions](PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md). Keep live approvals separate and collect fresh data for subsequent independent evaluation.

## Phase 7.4 frozen evaluation

Use `python -m scripts.evaluate74` for the reused 38 jobs. The two previously inspected DevOps fixtures belong to development. Run `python -m scripts.evaluate74 --holdout` for the separate 12-role annotated split. The latter has 108 gold groups, no length padding and recurring annotation structures. Its initial fingerprint is in outputs/phase74/holdout/freeze.json. Do not tune on its results and claim independent verification.

Use `python -m scripts.evaluate74 --report-only` for checkpoint discovery. See [metric definitions and interpretation](PHASE_07_4_EXTRACTION_SEMANTIC_RELIABILITY_REPORT.md). Keep scripted preservation, curated extraction, historical live replay and new authorized provider runs separate.

## Phase 7.3 | Local verification

Use scripts.phase73_cases with scripts.evaluate73 for 38 synthetic jobs and scripts.quality73 for 25 classifier cases. Role splits share templates. Scripted labels measure pipeline preservation. Keep live and independently annotated results separate. [Denominators and measurements](PHASE_07_3_FULL_STACK_VERIFICATION_REPORT.md).

Phase 5 used only local synthetic cases for scoring and document evaluation. The following resources were reviewed through their publishers' documentation. None offers a ready-made, independently adjudicated mapping from job requirement groups to resume statements, explicit constraints, unresolved cases and review items. No third-party resumes were downloaded. No model was trained.

## Candidate sources

| Resource and scope | Rights and privacy checks | Proposed benchmark and remaining labels |
|---|---|---|
| [SkillSpan paper](https://aclanthology.org/2022.naacl-main.366/) and [author distribution](https://huggingface.co/datasets/jjzha/skillspan/tree/main). About 14,500 English job posting sentences with hard and soft skill spans. | The distribution lists CC BY 4.0. Pin the release, credit the authors, link the license and mark transformations. Inspect job text for incidental identifiers. | First choice for a separate extraction benchmark. Compare spans and normalized names on the original test split. Annotate priority, alternatives and qualifications separately. No paired resume evidence. |
| [European Commission ESCO](https://esco.ec.europa.eu/en/about-esco/what-esco). The overview lists 3,039 occupations and 13,939 skills in 28 languages with occupational links. | The [reuse FAQ](https://esco.ec.europa.eu/en/about-esco/faq) requires the appropriate Commission acknowledgment and marking adaptations. Pin a version. Public concept data has low personal-data risk. | Use concept IDs, labels and relationships for alias tests. Have reviewers distinguish equivalence from related concepts. Occupation links cannot demonstrate an individual's skills. |
| [O*NET database](https://www.onetcenter.org/database.html). US occupational tasks, skill descriptors and ratings across multiple files. | [Database 31.0 terms](https://www.onetcenter.org/license_db.html) cover specified downloads under CC BY 4.0 with exceptions. Include USDOL/ETA credit, version, license, trademark, modification and non-endorsement notices as applicable. Use aggregate descriptors only. | Sample task wording for reviewer-designed responsibility and hard-negative retrieval tests. Ratings describe occupations. They cannot validate resume evidence strength or policy weights. |
| [Careerflow ResumeBench](https://huggingface.co/datasets/Careerflow/ResumeBench). PDF parsing with structured JSON across 14 sections. The card describes 300 documents, 153 synthetic, with 20 publicly released. | Card lists CC BY 4.0. Full access is controlled. Confirm the terms and provenance for each subset. Real resumes pose reidentification risks. Require a verified synthetic-only manifest before acquisition. | Compare section boundaries and attribution where aligned. Separate scanned pages from extractable text. Add statement-level source IDs and job links. No direct scoring labels. |
| [Vanetik vacancy and resume dataset](https://github.com/NataliaVanetik/vacancy-resume-matching-dataset). 65 anonymized DOCX resumes, five vacancies and human ranking annotations for the first 30 CVs. | Repository identifies GPL-3.0. Confirm underlying rights, redistribution conditions, consent and reidentification risk before any access. Keep outside source control. | Potential source for pair relevance review only after rights clearance. Rankings are unsuitable targets for CareerLens. Require fresh claim, conflict and qualification labels. |

## Recommendation evaluation extension

Use the pinned synthetic recommendation splits for regression. Their review artifacts are unreviewed. For new pairs annotate relevant evidence and approved guidance separately, acceptable claim scope, explicit exclusions, qualifications, alternatives and abstention. Include neighboring analyses with identical E numbers to test isolation. Have two independent reviewers assess relevance, faithfulness, privacy and usefulness without seeing generation mode, then adjudicate disagreements. Record retrieval failures separately from invalid citations and unsupported claims. Obtain separate permission before any external transmission. Keep private examples out of review exports and version control.

## Proposed protocol

1. Verify provenance and terms before acquisition. Record version, hash, attribution, approved purpose, retention deadline and access controls in a manifest. See the [CC BY 4.0 conditions](https://creativecommons.org/licenses/by/4.0/) where applicable. Keep raw material local and isolated from external providers.
2. Start with job spans and a synthetic-only parsing split. Preserve original splits. For new pairs separate templates, authors, near duplicates and employers across development and sealed holdout. Stratify by role, document structure, negation and qualification type.
3. Have two reviewers independently annotate explicit requirements, groups, linked evidence IDs, quality, qualifications and applicable gaps. Allow unknowns and record disagreement before adjudication. Blind reviewers to system scores. Retain hard negatives and omissions.
4. Report extraction span precision and recall, attribution accuracy, member retrieval, quality confusion, unresolved rates, gap F1 and full-pair failures by stratum. Compare arithmetic to policy separately. Assess weight sensitivity with independent judgments of evidence sufficiency. Do not use hiring outcomes, protected attributes or candidate rankings as scoring targets.
5. Freeze changes before evaluating the sealed split. Publish only approved aggregate results, denominators and limitations. Stop use and remove affected records on a rights or privacy issue.
