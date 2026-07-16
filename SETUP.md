# Setup guide

## 1. Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm run setup
```

Windows PowerShell activation: `.venv\\Scripts\\Activate.ps1`.

## 2. Build the private knowledge base

Edit the four files created under `data/private/`:

1. `CAREER_DATABASE.json`: exact employers, titles, dates, education, and role context.
2. `ACHIEVEMENTS_LIBRARY.json`: one fact per record with source notes and verified metrics.
3. `SKILLS_TAXONOMY.json`: only tools and methods the candidate can credibly discuss.
4. `AI_LANGUAGE_RULES.json`: language preferences and human-voice checks.

Use `needs_verification: true` for uncertain facts. Do not estimate a metric and later treat it as verified.

## 3. Add privacy terms

Edit `config/privacy_scan.json` with names, emails, employers, schools, clients, and other identifiers that must never appear in the public repository. The scanner intentionally skips ignored private data and checks the distributable package.

## 4. Validate the installation

```bash
npm test
npm run privacy
```

## 5. Use with an AI coding agent

Copy `skills/resume-generator-setup/` into the agent's skill directory, or point the agent to its `SKILL.md`. Then ask:

> Set up my private resume knowledge base from my existing resume and interview notes. Mark uncertain facts for verification and do not invent missing metrics.

The skill keeps the process evidence-first and routes the agent through the required artifacts and final checks.
