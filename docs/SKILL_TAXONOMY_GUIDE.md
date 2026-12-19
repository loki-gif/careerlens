# Skill taxonomy 1.0.0

## Phase 8.3 | Local reliability

The frozen 383 concepts and 62 aliases are unchanged. The offline verification script rebuilds into outputs/phase83/taxonomy from the pinned local O*NET CSV and supplement. The English phrase rules in src/competencies.py are separately authored recognizers. They reuse known identities or supply a phrase identifier, without amending source records or licensing. User edits never expand the index.

A taxonomy groups names, spellings and relationships. A training dataset supplies examples from which a model learns. CareerLens uses the taxonomy for lookup, with no training step. Matching a job term never adds resume evidence.

## Source selection

| Candidate | Coverage, format and rights | Decision |
|---|---|---|
| [O*NET 31.1 database](https://www.onetcenter.org/database.html) | US workplace software examples, occupation and Element IDs in CSV. [Attribution terms](https://www.onetcenter.org/license_db.html) under CC BY 4.0 | Used only names also on the reviewed local list. Repeated occupational examples collapse to one concept. Family IDs can repeat across concepts. |
| [ESCO download](https://esco.ec.europa.eu/en/use-esco/download) | European occupation and skill URIs, multilingual preferred and alternative terms and occupation links. [Service versions](https://esco.ec.europa.eu/en/use-esco/use-esco-services-api) include 1.2.1. [Reuse conditions](https://esco.ec.europa.eu/en/use-esco/download/privacy-statement) cover Commission reuse and attribution. Check distribution-specific terms separately from API code. | No import or measured download size. Broader occupational mapping and multilingual disambiguation require separate review. |
| CareerLens supplement | English JSON, authored spellings, relationships and ambiguity rules | Defines the selection boundary and fills technology and qualification gaps. No third-party list scraped. |

Retain [the redistribution notice](../data/taxonomy/LICENSES.md). The adapted O*NET material is attributed to USDOL/ETA. Changes include selection, collapsing rows, internal naming, aliases, classification and relationships. There is no endorsement. Review redistribution rights separately for new sources.

The pinned 3,554,236-byte CSV had 31,821 rows and 8,753 distinct case-folded workplace examples. Of 383 packaged concepts, 96 matched official examples by case-insensitive equality and 287 came only from the supplement. There are 62 aliases, 445 searchable surfaces, 14 ambiguity flags and 16 domains. Categories cover 236 tools, 110 technical, 13 people skills, 10 credentials, nine education and five domain concepts. These are inventory figures. Measure quality against annotated jobs.

## Verify or rebuild from the repository root

The committed package works offline. Run `python -m scripts.build_taxonomy` to verify it. For an optional rebuild in PowerShell use the exact pinned release.

```powershell
New-Item -ItemType Directory -Force outputs/phase81/baseline
curl.exe -fsSL --max-time 25 --max-filesize 8000000 https://www.onetcenter.org/dl_files/database/db_31_1_csv/software_skills.csv -o outputs/phase81/baseline/software_skills.csv
python -m scripts.build_taxonomy --source outputs/phase81/baseline/software_skills.csv
git diff -- data/taxonomy
```

The builder checks the SHA-256 pin and headers before compiling. The [manifest](../data/taxonomy/manifest.json) records raw, supplement and compiled hashes. Two independent rebuilds matched byte for byte. The compiled hash is `2f752a20622085e5d0916343fe91bdb278060a17b16867d741d6a71919726b3a`. Runtime checks the package version, content hash, record count and index invariants. A checksum detects drift within a trusted checkout. It cannot authenticate a replacement of both package and manifest.

## Maintaining the list

Review unknown surfaces privately. Check ambiguous uses and negative examples, add a canonical entry or an equivalent alias to technology_supplement.json and review its category, domain, parent and ambiguity flags. Bump versions together and rebuild. Label IDs use the first 16 hex characters of SHA-256 over normalized names, so renaming affects identity. Reject duplicates, broken references and cycles. Re-run taxonomy tests, extraction regressions and a new independent evaluation after changes. Keep raw dumps and provider output outside Git. Never promote unknowns automatically or equate a parent with all its children.
