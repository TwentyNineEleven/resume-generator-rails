# Job-specific workflow

Each application lives in `outputs/applications/<Company - Role - YYYYMMDD>/`.

Required artifacts:

- `JD.txt`
- `JD_LANGUAGE_MAP.json`
- `KEYWORD_STRATEGY.json` and `KEYWORD_STRATEGY.md`
- `ROLE_MEMORY.json`
- `EVIDENCE_MAP.json`
- `BULLET_REVIEW.json` (manual decisions)
- `BULLET_AUDIT.json` (automatic checks)
- `RESUME.md` and `RESUME.json`
- `FINALIZATION_REPORT.json`
- `RESUME.docx`

Order of operations:

1. Save the JD before analysis.
2. Generate and read the keyword strategy.
3. Write a pain-point compass and map P1/P2 language to verified evidence.
4. Select roles in reverse chronology. Display titles exactly as stored.
5. Draft every bullet in XYZ form: outcome, action/method, proof.
6. Record a manual bullet decision: `keep`, `rewrite`, `replace`, `remove`, or `needs_user_fact`.
7. Validate structured data and resolve all blockers.
8. Finalize. Ship only at 90%+ fillable P1 coverage, unless the report documents a real unfillable gap.
9. Generate DOCX from validated JSON.

The raw JD match is informational. Fillable P1 coverage is the gate because it counts only terms supported by the candidate's evidence.
