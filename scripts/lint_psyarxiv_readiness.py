#!/usr/bin/env python3
"""
Deterministic PsyArXiv + CARE + PNAS Pre-Moderation Readiness Linter
====================================================================
Implements 7 structural checks distilled from:
  - PsyArXiv Policies (updated Dec 2, 2026: https://www.psyarxiv.org/about/policies)
  - Knoechel, Schweizer, ..., & Aczel (2024) CARE Principles (doi:10.31234/osf.io/g3m5f)
  - PNAS Generative AI Policy (https://www.pnas.org/post/update/pnas-policy-for-chatgpt-generative-ai)
  - Post-mortem Lesson LL-20261223-001

Usage:
    python scripts/lint_psyarxiv_readiness.py path/to/manuscript.md [--allow-public-personal-email]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PERSONAL_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "aol.com"}
PROHIBITED_GENRE_TOKENS = (
    "protocol blueprint",
    "pilot rct blueprint",
    "study plan",
    "study protocol",
    "clinical trial protocol",
    "research proposal",
)
AI_AUTHOR_TOKENS = ("chatgpt", "gpt-4", "gpt-5", "gemini", "claude", "co-scientist", "antigravity", "openai", "anthropic", "llm")


def lint_manuscript(md_path: Path, allow_public_personal_email: bool = False) -> dict:
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    total_chars = max(1, len(text))

    checks: dict[str, dict] = {}
    failures: list[str] = []

    header_block = "\n".join(lines[:35])

    # 1. Title-page contact email check (PsyArXiv Requirements bullet 6)
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", header_block)
    public_emails = [e for e in emails if not e.lower().endswith("@users.noreply.github.com")]
    if not public_emails:
        checks["title_page_contact_email"] = {
            "pass": False,
            "detail": "Missing public correspondence email on Title Page (first 35 lines). Supply a dedicated public scholar alias via PUBLIC_SCHOLAR_CONTACT_EMAIL.",
        }
        failures.append("title_page_contact_email")
    else:
        domains = [e.split("@", 1)[1].lower() for e in public_emails]
        if not allow_public_personal_email and all(d in PERSONAL_EMAIL_DOMAINS for d in domains):
            checks["title_page_contact_email"] = {
                "pass": False,
                "detail": "Found personal webmail domain on Title Page; prefer a dedicated public scholar alias (or pass --allow-public-personal-email if explicitly designated).",
            }
            failures.append("title_page_contact_email")
        else:
            checks["title_page_contact_email"] = {
                "pass": True,
                "detail": f"Public correspondence email present in title block (domain(s): {', '.join(sorted(set(domains)))}).",
            }

    # 2. No AI Co-Authorship check (PNAS Policy #1 + CARE Principle 6)
    author_lines = [ln for ln in lines[:35] if re.match(r"(?i)^\s*\*\*?authors?\b", ln)]
    ai_in_authors = [tok for tok in AI_AUTHOR_TOKENS if any(tok in ln.lower() for ln in author_lines)]
    checks["no_ai_coauthorship"] = {
        "pass": not ai_in_authors,
        "matched_ai_tokens": ai_in_authors,
        "detail": "No AI/LLM systems listed in Author byline." if not ai_in_authors else f"Prohibited AI tokens found on Author line: {ai_in_authors}.",
    }
    if ai_in_authors:
        failures.append("no_ai_coauthorship")

    # 3. Dedicated Early Ethics & Originating IRB/ERB Oversight Section (within first 40% of text)
    ethics_heading = re.search(r"(?im)^##+\s+.*(ethics|irb|institutional review board|ethical oversight).*$", text)
    docket_pat = re.compile(
        r"(protocol\s*#?\s*[A-Z0-9-]{3,}|irb\s*(#|no\.?|number|protocol|determination|exemption\s+id)|erb\s*protocol|non-human[- ]subjects?\s+aggregate)",
        re.IGNORECASE,
    )
    if not ethics_heading:
        checks["early_irb_ethics_oversight"] = {
            "pass": False,
            "detail": "Missing dedicated Ethics / IRB Oversight heading. Add an early '## Ethics and IRB Oversight' section naming originating ERB/IRB protocol numbers or institutional determination.",
        }
        failures.append("early_irb_ethics_oversight")
    else:
        pos_pct = round(100.0 * ethics_heading.start() / total_chars, 1)
        sec_slice = text[ethics_heading.start() : ethics_heading.start() + 3000]
        has_docket = bool(docket_pat.search(sec_slice))
        is_early = pos_pct <= 40.0
        ok = has_docket and is_early
        checks["early_irb_ethics_oversight"] = {
            "pass": ok,
            "position_pct": pos_pct,
            "has_docket_or_non_hs_classification": has_docket,
            "detail": (
                f"Ethics heading at {pos_pct}% of text with explicit IRB/ERB protocol citation."
                if ok
                else f"Ethics heading at {pos_pct}% (target <= 40%) and explicit protocol/docket match={has_docket}."
            ),
        }
        if not ok:
            failures.append("early_irb_ethics_oversight")

    # 4. Genre separation: no prohibited standalone protocol/study-plan title framing unless Stage 1 Registered Report
    title_line = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("# ")), "")
    is_stage1_rr = "registered report" in header_block.lower()
    matched_prohibited = [tok for tok in PROHIBITED_GENRE_TOKENS if tok in title_line.lower()]
    genre_ok = (not matched_prohibited) or is_stage1_rr
    checks["empirical_genre_separation"] = {
        "pass": genre_ok,
        "title": title_line,
        "matched_prohibited_tokens": matched_prohibited,
        "detail": (
            "Title avoids prohibited standalone protocol/study-plan framing."
            if genre_ok
            else f"Title contains {matched_prohibited} without explicit Stage 1 Registered Report framing; separate prospective protocols onto OSF Registrations/Zenodo and link from Statements."
        ),
    }
    if not genre_ok:
        failures.append("empirical_genre_separation")

    # 5. Complete APA 7th empirical manuscript sections
    required_sections = {
        "abstract": r"(?im)^##+\s+abstract\b",
        "introduction": r"(?im)^##+\s+(\d+\.?\s+)?introduction\b",
        "methods": r"(?im)^##+\s+(\d+\.?\s+)?(materials\s+and\s+)?methods?\b",
        "results": r"(?im)^##+\s+(\d+\.?\s+)?results?\b",
        "discussion": r"(?im)^##+\s+(\d+\.?\s+)?discussion\b",
        "references": r"(?im)^##+\s+(\d+\.?\s+)?(verified\s+)?references\b",
    }
    missing_secs = [name for name, pat in required_sections.items() if not re.search(pat, text)]
    checks["complete_apa_empirical_sections"] = {
        "pass": not missing_secs,
        "missing": missing_secs,
        "detail": "All core APA empirical headings present." if not missing_secs else f"Missing top-level headings: {missing_secs}.",
    }
    if missing_secs:
        failures.append("complete_apa_empirical_sections")

    # 6. Dataset & code persistent DOI citations inside References section
    ref_match = re.search(required_sections["references"], text)
    if not ref_match:
        checks["dataset_and_code_reference_dois"] = {
            "pass": False,
            "detail": "Cannot check dataset/code DOIs because References heading is missing.",
        }
        failures.append("dataset_and_code_reference_dois")
    else:
        ref_text = text[ref_match.start() :]
        has_dataset_ref = bool(re.search(r"(?i)(dataset|data\s+set|microdata|repository|survey\s+data|\[data\s+set\])", ref_text))
        has_code_ref = bool(re.search(r"(?i)(zenodo|software|computer\s+software|code|github|\[computer\s+software\])", ref_text))
        has_doi_in_refs = bool(re.search(r"https?://doi\.org/10\.\d{4,9}/", ref_text))
        ok_refs = has_dataset_ref and has_code_ref and has_doi_in_refs
        checks["dataset_and_code_reference_dois"] = {
            "pass": ok_refs,
            "has_dataset_entry": has_dataset_ref,
            "has_code_entry": has_code_ref,
            "has_persistent_doi": has_doi_in_refs,
            "detail": (
                "References include persistent-DOI citations for datasets and analysis code."
                if ok_refs
                else "PsyArXiv Author Guidelines require citing all datasets AND program code with persistent identifiers (DOIs) inside References."
            ),
        }
        if not ok_refs:
            failures.append("dataset_and_code_reference_dois")

    # 7. PNAS + CARE Responsible AI Compliance (Methods placement, usage dates, originality/non-AI figures, CARE checklist, CRediT)
    has_credit = bool(re.search(r"(?i)\bCRediT\b|conceptualization.*methodology", text))
    methods_match = re.search(required_sections["methods"], text)
    methods_slice = ""
    if methods_match:
        next_h2 = re.search(r"(?m)^##\s+", text[methods_match.end() :])
        methods_end = methods_match.end() + next_h2.start() if next_h2 else len(text)
        methods_slice = text[methods_match.start() : methods_end]
    ai_in_methods = bool(re.search(r"(?i)(generative ai|large language model|llm|ai[- ]assisted|co-scientist|antigravity|care checklist)", methods_slice))
    has_usage_dates = bool(re.search(r"(?i)(between|during|in)\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|202\d)", text))
    has_care_ref = bool(re.search(r"(?i)(care\s+(checklist|principles|report)|g3m5f|knoechel)", text))
    has_non_ai_figure_attest = bool(re.search(r"(?i)(deterministic.*figure|no generative[- ]ai.*image|zero generative[- ]ai.*(figure|image))", text))

    sub_flags = {
        "credit_statement": has_credit,
        "ai_disclosed_in_methods_pnas": ai_in_methods,
        "usage_dates_reported_care7": has_usage_dates,
        "care_checklist_or_knoechel_cited": has_care_ref,
        "deterministic_non_ai_figures_pnas3": has_non_ai_figure_attest,
    }
    ok_ai = all(sub_flags.values())
    checks["pnas_and_care_ai_compliance"] = {
        "pass": ok_ai,
        "subchecks": sub_flags,
        "detail": (
            "Satisfies PNAS (Methods placement, non-AI data figures) and CARE (dates, CARE checklist, CRediT)."
            if ok_ai
            else f"Missing PNAS/CARE transparency items: {[k for k, v in sub_flags.items() if not v]}."
        ),
    }
    if not ok_ai:
        failures.append("pnas_and_care_ai_compliance")

    return {
        "file": str(md_path),
        "status": "PASS" if not failures else "FAIL",
        "failed_checks": failures,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint a manuscript Markdown file against PsyArXiv, CARE (2024), and PNAS policies.")
    parser.add_argument("manuscript_md", type=Path, help="Path to manuscript Markdown file.")
    parser.add_argument(
        "--allow-public-personal-email",
        action="store_true",
        help="Allow webmail domains (e.g. gmail.com) if explicitly designated as a public scholar correspondence email.",
    )
    args = parser.parse_args()
    if not args.manuscript_md.exists():
        print(json.dumps({"status": "ERROR", "detail": f"File not found: {args.manuscript_md}"}))
        return 2
    report = lint_manuscript(args.manuscript_md, allow_public_personal_email=args.allow_public_personal_email)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
