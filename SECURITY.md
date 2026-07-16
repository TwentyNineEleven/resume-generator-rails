# Security and privacy

Keep candidate data in ignored directories. Do not open-source source resumes, application outputs, interview notes, or private configuration.

Before publishing:

1. Add identifying strings to `config/privacy_scan.json`.
2. Run `npm run privacy`.
3. Inspect `git status` and `git diff --cached`.
4. Check repository history, not only the working tree.
5. If private data was ever committed, rotate exposed credentials and rewrite history before sharing.

Report security concerns through a private channel to the repository owner rather than a public issue.
