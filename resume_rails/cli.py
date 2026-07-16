from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "data" / "private"
EXAMPLE = ROOT / "examples" / "fictional-candidate"
OUTPUTS = ROOT / "outputs" / "applications"

STOPWORDS = {
    "about", "after", "also", "and", "are", "been", "being", "but", "can", "company",
    "for", "from", "have", "into", "job", "more", "our", "role", "that", "the", "their",
    "they", "this", "through", "using", "with", "will", "you", "your", "years", "work"
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def private_file(name: str) -> Path:
    path = PRIVATE / name
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run `npm run setup` first.")
    return path


def cmd_setup(_args):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    copied = []
    for source in EXAMPLE.glob("*.json"):
        if source.name in {"RESUME.json", "BULLET_REVIEW.json"}:
            continue
        target = PRIVATE / source.name
        if not target.exists():
            shutil.copy2(source, target)
            copied.append(target)
    print("Created private starter files:" if copied else "Private starter files already exist.")
    for path in copied:
        print(f"- {path.relative_to(ROOT)}")
    print("Replace all fictional content with verified candidate facts. Private files are gitignored.")


def parse_company_role(jd: str):
    lines = [line.strip() for line in jd.splitlines() if line.strip()]
    role = "Target Role"
    company = "Target Company"
    for line in lines[:20]:
        m = re.match(r"(?:job title|position|role)\s*[:|-]\s*(.+)", line, re.I)
        if m:
            role = m.group(1).strip()
        m = re.match(r"(?:company|organization)\s*[:|-]\s*(.+)", line, re.I)
        if m:
            company = m.group(1).strip()
    if role == "Target Role" and lines:
        role = lines[0][:100]
    clean = lambda value: re.sub(r"[\\/:*?\"<>|]+", " ", value).strip()
    return clean(company), clean(role)


def cmd_derive_name(args):
    jd = Path(args.jd_file).read_text(encoding="utf-8")
    company, role = parse_company_role(jd)
    label = f"{company} - {role} - {date.today():%Y%m%d}"
    print(json.dumps({"company": company, "role": role, "application_label": label}, indent=2) if args.json else label)


def terms(text: str):
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#./-]{2,}", text.lower())
    return [w.strip("./-") for w in words if w not in STOPWORDS and len(w) > 2]


def evidence_corpus():
    career = read_json(private_file("CAREER_DATABASE.json"))
    achievements = read_json(private_file("ACHIEVEMENTS_LIBRARY.json"))
    skills = read_json(private_file("SKILLS_TAXONOMY.json"))
    return " ".join([
        json.dumps(career), json.dumps(achievements), json.dumps(skills)
    ]).lower()


def cmd_prompt(args):
    jd_path = Path(args.jd_file)
    jd = jd_path.read_text(encoding="utf-8")
    folder = OUTPUTS / args.name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "JD.txt").write_text(jd, encoding="utf-8")
    counts = Counter(terms(jd))
    corpus = evidence_corpus()
    ranked = []
    for term, count in counts.most_common(30):
        priority = "P1" if count >= 2 else "P2"
        fillable = bool(re.search(rf"\b{re.escape(term)}\b", corpus))
        ranked.append({"term": term, "count": count, "priority": priority, "fillable": fillable})
    p1 = [row for row in ranked if row["priority"] == "P1"]
    coverage = sum(row["fillable"] for row in p1) / len(p1) if p1 else 1.0
    language_map = {"terms": ranked, "p1_count": len(p1), "fillable_p1_coverage": round(coverage, 3)}
    write_json(folder / "JD_LANGUAGE_MAP.json", language_map)
    strategy = {
        "application_label": args.name,
        "jd_path": str((folder / "JD.txt").relative_to(ROOT)),
        "original_fillable_p1_coverage": round(coverage, 3),
        "high_priority_supported": [row["term"] for row in p1 if row["fillable"]],
        "high_priority_gaps": [row["term"] for row in p1 if not row["fillable"]],
        "instruction": "Use supported language naturally. Document unfillable gaps; never invent evidence."
    }
    write_json(folder / "KEYWORD_STRATEGY.json", strategy)
    md = [f"# Keyword strategy: {args.name}", "", f"Original fillable P1 coverage: {coverage:.0%}", "", "## Supported P1 terms", ""]
    md += [f"- {t}" for t in strategy["high_priority_supported"]] or ["- None identified"]
    md += ["", "## Real evidence gaps", ""]
    md += [f"- {t}" for t in strategy["high_priority_gaps"]] or ["- None identified"]
    md += ["", "Use only terms supported by the private knowledge base. Keyword matching never overrides truth.", ""]
    (folder / "KEYWORD_STRATEGY.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote JD and keyword strategy to {folder}")


def language_issues(text: str, rules: dict):
    lower = text.lower()
    issues = []
    for word in rules.get("tier_1_block", []):
        if re.search(rf"\b{re.escape(word.lower())}\b", lower):
            issues.append(f"blocked language: {word}")
    for phrase in rules.get("passive_phrases", []):
        if phrase.lower() in lower:
            issues.append(f"passive/generic phrase: {phrase}")
    for mark in rules.get("punctuation_block", []):
        if mark in text:
            issues.append(f"blocked punctuation: {mark}")
    return issues


def load_sources():
    career = read_json(private_file("CAREER_DATABASE.json"))
    achievements = read_json(private_file("ACHIEVEMENTS_LIBRARY.json"))
    roles = {r["id"]: r for r in career.get("roles", [])}
    achievement_ids = {a["id"] for a in achievements.get("achievements", []) if not a.get("needs_verification")}
    return career, roles, achievement_ids


def validate_resume(resume_path: Path):
    resume = read_json(resume_path)
    quality = read_json(ROOT / "config" / "quality_rules.json")
    language = read_json(private_file("AI_LANGUAGE_RULES.json"))
    _career, roles, achievement_ids = load_sources()
    failures, warnings = [], []
    all_text = json.dumps(resume, ensure_ascii=False)
    failures.extend(language_issues(all_text, language))
    summary_words = len(resume.get("summary", "").split())
    if not quality["summary_word_min"] <= summary_words <= quality["summary_word_max"]:
        warnings.append(f"summary length is {summary_words} words")
    seen_role_ids = set()
    for exp in resume.get("experience", []):
        rid = exp.get("role_id")
        if rid not in roles:
            failures.append(f"unknown role_id: {rid}")
            continue
        if rid in seen_role_ids:
            failures.append(f"duplicate role_id: {rid}")
        seen_role_ids.add(rid)
        if exp.get("title") != roles[rid].get("title"):
            failures.append(f"title mismatch for {rid}: expected {roles[rid].get('title')!r}")
        bullets = exp.get("bullets", [])
        if len(bullets) > quality["max_bullets_per_role"]:
            failures.append(f"too many bullets for {rid}: {len(bullets)}")
        for index, bullet in enumerate(bullets):
            obj = bullet if isinstance(bullet, dict) else {"text": str(bullet), "source_ids": []}
            text = obj.get("text", "").strip()
            source_ids = obj.get("source_ids", [])
            if quality["require_source_ids"] and not source_ids:
                failures.append(f"{rid}:{index} has no source_ids")
            missing = [sid for sid in source_ids if sid not in achievement_ids]
            if missing:
                failures.append(f"{rid}:{index} has unverified/unknown sources: {missing}")
            count = len(text.split())
            if not quality["bullet_word_min"] <= count <= quality["bullet_word_max"]:
                warnings.append(f"{rid}:{index} bullet length is {count} words")
            if not re.search(r"\d", text):
                warnings.append(f"{rid}:{index} has no quantified proof; verify whether a real metric exists")
    if re.search(r"TODO_|REPLACE_WITH_", all_text):
        failures.append("unresolved placeholder")
    return {"passed": not failures, "failures": sorted(set(failures)), "warnings": sorted(set(warnings))}


def cmd_validate(args):
    report = validate_resume(Path(args.resume_json))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


def cmd_finalize(args):
    folder = OUTPUTS / args.name
    required = ["JD.txt", "KEYWORD_STRATEGY.json", "KEYWORD_STRATEGY.md", "ROLE_MEMORY.json", "EVIDENCE_MAP.json", "BULLET_REVIEW.json", "RESUME.json"]
    missing = [name for name in required if not (folder / name).exists()]
    validation = validate_resume(folder / "RESUME.json") if (folder / "RESUME.json").exists() else {"passed": False, "failures": ["missing RESUME.json"], "warnings": []}
    strategy = read_json(folder / "KEYWORD_STRATEGY.json") if (folder / "KEYWORD_STRATEGY.json").exists() else {}
    review = read_json(folder / "BULLET_REVIEW.json") if (folder / "BULLET_REVIEW.json").exists() else {"reviews": []}
    valid_statuses = set(read_json(ROOT / "config" / "quality_rules.json")["manual_bullet_statuses"])
    bad_reviews = [r for r in review.get("reviews", []) if r.get("status") not in valid_statuses or not r.get("source_ids")]
    coverage = strategy.get("final_fillable_p1_coverage", strategy.get("original_fillable_p1_coverage", 0))
    blockers = []
    blockers += [f"missing artifact: {name}" for name in missing]
    blockers += validation["failures"]
    if bad_reviews:
        blockers.append(f"{len(bad_reviews)} invalid manual bullet review(s)")
    if coverage < 0.9 and not strategy.get("documented_unfillable_gap"):
        blockers.append(f"fillable P1 coverage {coverage:.0%} is below 90% without a documented real gap")
    audit = {"review_count": len(review.get("reviews", [])), "invalid_reviews": bad_reviews, "validation": validation}
    report = {"application_label": args.name, "passed": not blockers, "fillable_p1_coverage": coverage, "blockers": blockers, "warnings": validation["warnings"]}
    write_json(folder / "BULLET_AUDIT.json", audit)
    write_json(folder / "FINALIZATION_REPORT.json", report)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


def add_para(doc, text, style=None):
    try:
        return doc.add_paragraph(text, style=style) if style else doc.add_paragraph(text)
    except KeyError:
        return doc.add_paragraph(text)


def cmd_build_docx(args):
    try:
        from docx import Document
    except ImportError as exc:
        raise SystemExit("python-docx is required. Run `pip install -r requirements.txt`.") from exc
    resume_path = Path(args.resume_json)
    report = validate_resume(resume_path)
    if not report["passed"]:
        raise SystemExit("Resume validation failed. Fix blockers before DOCX generation.")
    resume = read_json(resume_path)
    template = ROOT / "templates" / "RESUME_TEMPLATE.docx"
    doc = Document(str(template)) if template.exists() else Document()
    for paragraph in list(doc.paragraphs):
        paragraph._element.getparent().remove(paragraph._element)
    add_para(doc, resume.get("name", ""), "Resume_Name")
    add_para(doc, resume.get("title_line", ""), "Resume_Tagline")
    add_para(doc, resume.get("contact", ""), "Resume_Contact")
    add_para(doc, "SUMMARY", "Resume_SectionHeader")
    add_para(doc, resume.get("summary", ""), "Resume_Summary")
    add_para(doc, "CORE COMPETENCIES", "Resume_SectionHeader")
    add_para(doc, " | ".join(resume.get("competencies", [])), "Resume_Competencies")
    add_para(doc, "PROFESSIONAL EXPERIENCE", "Resume_SectionHeader")
    for exp in resume.get("experience", []):
        add_para(doc, f"{exp.get('title', '')} | {exp.get('dates', '')}", "Resume_RoleTitle")
        add_para(doc, f"{exp.get('company', '')} | {exp.get('location', '')}", "Resume_Company")
        add_para(doc, exp.get("context", ""), "Resume_RoleIntro")
        for bullet in exp.get("bullets", []):
            text = bullet.get("text", "") if isinstance(bullet, dict) else str(bullet)
            add_para(doc, text, "Resume_Bullet")
    if resume.get("additional_experience"):
        add_para(doc, "ADDITIONAL EXPERIENCE", "Resume_SectionHeader")
        for item in resume["additional_experience"]:
            add_para(doc, f"{item.get('title', '')} | {item.get('org', '')}\t{item.get('dates', '')}", "Resume_AdditionalExperience")
    add_para(doc, "EDUCATION", "Resume_SectionHeader")
    for item in resume.get("education", []):
        add_para(doc, f"{item.get('school', '')} | {item.get('degree', '')} | {item.get('year', '')}", "Resume_Education")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    print(f"Wrote {output}")


def tracked_files():
    try:
        result = subprocess.run(["git", "ls-files"], cwd=ROOT, text=True, capture_output=True, check=True)
        return [ROOT / line for line in result.stdout.splitlines() if line]
    except subprocess.CalledProcessError:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and "data/private" not in str(p) and "outputs/applications" not in str(p)]


def cmd_privacy_scan(_args):
    config = read_json(ROOT / "config" / "privacy_scan.json")
    allow = {str(ROOT / p) for p in config.get("allow_paths", [])}
    extensions = set(config.get("scan_extensions", []))
    findings = []
    for path in tracked_files():
        if str(path) in allow or path.suffix.lower() not in extensions:
            continue
        try:
            if path.suffix.lower() == ".docx":
                with zipfile.ZipFile(path) as archive:
                    text = "\n".join(
                        archive.read(name).decode("utf-8", errors="ignore")
                        for name in archive.namelist()
                        if name.endswith((".xml", ".rels"))
                    )
            else:
                text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError, zipfile.BadZipFile):
            continue
        for literal in config.get("forbidden_literals", []):
            if literal and literal.lower() in text.lower():
                findings.append(f"{path.relative_to(ROOT)}: forbidden literal {literal!r}")
        for pattern in config.get("forbidden_regex", []):
            if re.search(pattern, text, re.I):
                findings.append(f"{path.relative_to(ROOT)}: forbidden pattern {pattern!r}")
    print(json.dumps({"passed": not findings, "findings": findings}, indent=2))
    raise SystemExit(0 if not findings else 1)


def build_parser():
    parser = argparse.ArgumentParser(prog="resume-rails")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup").set_defaults(func=cmd_setup)
    derive = sub.add_parser("derive-name")
    derive.add_argument("--jd-file", required=True)
    derive.add_argument("--json", action="store_true")
    derive.set_defaults(func=cmd_derive_name)
    prompt = sub.add_parser("prompt")
    prompt.add_argument("--name", required=True)
    prompt.add_argument("--jd-file", required=True)
    prompt.set_defaults(func=cmd_prompt)
    validate = sub.add_parser("validate")
    validate.add_argument("--resume-json", required=True)
    validate.set_defaults(func=cmd_validate)
    finalize = sub.add_parser("finalize")
    finalize.add_argument("--name", required=True)
    finalize.set_defaults(func=cmd_finalize)
    docx = sub.add_parser("build-docx")
    docx.add_argument("--resume-json", required=True)
    docx.add_argument("--output", required=True)
    docx.set_defaults(func=cmd_build_docx)
    sub.add_parser("privacy-scan").set_defaults(func=cmd_privacy_scan)
    return parser


def main():
    args = build_parser().parse_args()
    args.func(args)
