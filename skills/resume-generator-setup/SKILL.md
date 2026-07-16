---
name: resume-generator-setup
description: Set up, audit, or operate the Resume Generator Rails package for a new candidate. Use when importing career history, building the private evidence database, tailoring a resume to a job description, reviewing XYZ bullets, running truth and human-voice checks, generating DOCX files, or preparing a privacy-safe fork for another person.
---

# Resume Generator Setup

Treat candidate facts as private evidence, not prompt decoration. Never invent or upgrade titles, dates, metrics, tools, clients, education, or scope.

## Set up a candidate

1. Read `README.md`, `SETUP.md`, and `docs/DATA_MODEL.md` from the package root.
2. Run `python3 -m venv .venv`, activate it, install `requirements.txt`, then run `npm run setup`.
3. Interview the candidate or parse supplied source files into `data/private/`.
4. Preserve exact job titles. Give each role and achievement a stable ID.
5. Mark uncertain records `needs_verification: true`; never use them as final proof.
6. Add private identifiers to `config/privacy_scan.json` and run `npm run privacy`.
7. Run `npm test` before declaring setup complete.

Use the fictional example only to understand structure. Never copy its facts into a real candidate profile.

## Tailor to a JD

1. Save the JD and derive an application label.
2. Run `npm run prompt -- --name "<label>" --jd-file <path>`.
3. Read `KEYWORD_STRATEGY.md` before drafting.
4. Create every required artifact listed in `docs/WORKFLOW.md`.
5. Map each P1/P2 term to verified evidence or document it as a real gap.
6. Write bullets in XYZ form and attach `source_ids`.
7. Review every bullet with an allowed status. Prefer a truthful unquantified bullet over a fabricated metric.
8. Run validation, finalization, DOCX generation, and privacy scanning in that order.

## Ship gate

Ship only when:

- exact-title and source checks pass
- all bullets have manual reviews
- blocked language and punctuation are absent
- fillable P1 coverage is at least 90%, or a real unfillable gap is documented
- finalization has no blockers
- DOCX generation and privacy scanning pass

Treat the language checker as a human-voice heuristic. Never claim it can prove authorship or guarantee passage through an AI detector.

Read [QUALITY_RAILS.md](references/QUALITY_RAILS.md) when diagnosing a failed finalization or coaching a candidate on evidence quality.
