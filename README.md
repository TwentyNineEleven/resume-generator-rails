# Resume Generator Rails

A standalone, evidence-first system for producing truthful, job-tailored resumes without committing a candidate's private career data.

The package includes:

- structured career, achievement, skill, and language-rule schemas
- fictional seed data that shows the expected level of detail
- JD priority and fillable-keyword analysis
- source-backed XYZ bullet review
- exact-title and unsupported-claim checks
- human-voice and AI-pattern checks
- sanitized DOCX resume and cover-letter templates
- a DOCX sanitizer for removing embedded content and metadata
- a final ship gate and privacy scanner
- a Codex/Claude-compatible setup skill

## Quick start

Requirements: Python 3.10+ and `pip`. Node/npm are optional conveniences for the commands below.

```bash
git clone <YOUR-REPOSITORY-URL>
cd resume-generator-rails
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm run setup
npm test
```

`npm run setup` copies fictional starter files to `data/private/`. Replace every fictional field with verified facts. That directory and application outputs are ignored by Git.

## Create a tailored application

```bash
npm run derive-name -- --jd-file /path/to/JD.txt
npm run prompt -- --name "Company - Role - YYYYMMDD" --jd-file /path/to/JD.txt
```

Read the generated `KEYWORD_STRATEGY.md`, then create the resume artifacts described in [docs/WORKFLOW.md](docs/WORKFLOW.md). Finish with:

```bash
npm run validate -- --resume-json "outputs/applications/Company - Role - YYYYMMDD/RESUME.json"
npm run finalize -- --name "Company - Role - YYYYMMDD"
npm run build-docx -- --resume-json "outputs/applications/Company - Role - YYYYMMDD/RESUME.json" --output "outputs/applications/Company - Role - YYYYMMDD/RESUME.docx"
npm run privacy
```

The finalizer blocks delivery when title integrity, source evidence, manual bullet review, language checks, or 90% fillable P1 coverage fail. A real evidence gap should remain a documented gap, never an invented claim.

## Private-data boundary

Never put real candidate content in examples, config, tests, or templates. Keep it in `data/private/` and `outputs/applications/`, both ignored by Git. Before publishing a fork, add identifying terms to `config/privacy_scan.json` and run `npm run privacy`.

Sanitize any replacement Word template before committing it:

```bash
python3 scripts/sanitize_docx_template.py templates/RESUME_TEMPLATE.docx
```

## AI detection note

No tool can reliably prove whether text was written by AI. This project does not claim to defeat detectors. It flags generic language, repetitive structure, punctuation patterns, and unsupported polish so the candidate can write more specific, natural, evidence-backed material.

See [SETUP.md](SETUP.md), [docs/DATA_MODEL.md](docs/DATA_MODEL.md), and the bundled [setup skill](skills/resume-generator-setup/SKILL.md).
