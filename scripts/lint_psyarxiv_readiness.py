#!/usr/bin/env python3
"""
Deterministic PsyArXiv Pre-Moderation Readiness Linter
======================================================
Implements the 6 structural checks distilled from PsyArXiv's December 2026
Policies (https://www.psyarxiv.org/about/policies) and post-mortem LL-20261223-001
so future empirical psychology manuscripts pass pre-moderation on submission #1.

Usage:
    python scripts/lint_psyarxiv_readiness.py path/to/manuscript.md [--allow-email-domain example.org]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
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


def lint_manuscript(md_path: Path, allow_public_personal_email: bool = False) -> dict:
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    total_chars = max(1, len(text))

    checks: dict[str, dict] = {}
    failures: list[str] = []

    # 1. Title-page contact email check (first 35 lines)
    header_block = "\n".join(lines[:35])
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", header_block)
    public_emails = [e for e in emails if not e.lower().endswith("@users.noreply.github.com")]
    if not public_emails:
        checks["title_page_contact_email"] = {
            "pass": False,
            "detail": "Missing public correspondence email on Title Page (first 35 lines). Use a dedicated public scholar alias via PUBLIC_SCHOLAR_CONTACT_EMAIL.",
        }
        failures.append("title_page_contact_email")
    else:
        domains = [e.split("@", 1)[1].lower() for e in public_emails]
        if not allow_public_personal_email and all(d in PERSONAL_EMAIL_DOMAINS for d in domains):
            checks["title_page_contact_email"] = {
                "pass": False,
                "detail": "Found personal webmail domain on Title Page; prefer a dedicated public scholar alias (or pass --allow-public-personal-email if explicitly designated for public correspondence).",
            }
            failures.append("title_page_contact_email")
        else:
            checks["title_page_contact_email"] = {
                "pass": True,
                "detail": f"Public correspondence email present in title block (domain(s): {', '.join(sorted(set(domains)))}).",
            }

    # 2. Dedicated Early Ethics & Originating IRB/ERB Oversight Section (within first 35% of manuscript)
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

    # 3. Genre separation: no prohibited standalone protocol/study-plan title framing unless Stage 1 Registered Report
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
            else f"Title contains {matched_prohibited} without explicit Stage 1 Registered Report framing; separate prospective protocols onto OSF Registrations/Zenodo and link them from Statements."
        ),
    }
    if not genre_ok:
        failures.append("empirical_genre_separation")

    # 4. Complete APA 7th empirical manuscript sections
    required_sections = {
        "abstract": r"(?im)^##+\s+abstract\b",
        "introduction": r"(?im)^##+\s+(\d+\.?\s+)?introduction\b",
        "methods": r"(?im)^##+\s+(\d+\.?\s+)?methods?\b",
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

    # 5. Dataset & code persistent DOI citations inside References section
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
                else "PsyArXiv Author Guidelines require citing all datasets AND program code with persistent identifiers (DOIs) inside the References list."
            ),
        }
        if not ok_refs:
            failures.append("dataset_and_code_reference_dois")

    # 6. CRediT Authorship & Responsible AI Disclosure
    has_credit = bool(re.search(r"(?i)\bCRediT\b|conceptualization.*methodology", text))
    has_ai_disc = bool(re.search(r"(?i)(responsible ai|ai[- ]assisted|large language model|llm|co-scientist|antigravity)", text))
    ok_disc = has_credit and has_ai_disc
    checks["credit_and_ai_disclosure"] = {
        "pass": ok_disc,
        "has_credit_statement": has_credit,
        "has_ai_disclosure": has_ai_disc,
        "detail": (
            "CRediT authorship roles and transparent AI/LLM disclosure present."
            if ok_disc
            else f"Missing required transparency items (CRediT={has_credit}, AI disclosure={has_ai_disc})."
        ),
    }
    if not ok_disc:
        failures.append("credit_and_ai_disclosure")

    return {
        "file": str(md_path),
        "status": "PASS" if not failures else "FAIL",
        "failed_checks": failures,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint a manuscript Markdown file against PsyArXiv Dec 2026 pre-moderation policies.")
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
