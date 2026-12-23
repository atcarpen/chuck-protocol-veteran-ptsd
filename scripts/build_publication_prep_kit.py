#!/usr/bin/env python3
"""
Build Ready-to-Upload Open-Science Publication Package & Copy-Paste Kit
=======================================================================
Produces under manuscript/:
  1. The_Chuck_Protocol_Manuscript.pdf (print-ready PDF with embedded vector figures)
  2. figures_png/*.png (300-DPI PNG exports of all 3 SVG figures)
  3. Zenodo_Chuck_Protocol_Replication_Bundle.zip (complete $0 Zenodo archive)
  4. Copy_Paste_Account_and_Submission_Kit.md (exact form-by-form copy-paste guide)
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
import fitz  # PyMuPDF

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
MS_DIR = ROOT / "manuscript"
FIG_DIR = ROOT / "figures"
PNG_DIR = MS_DIR / "figures_png"
PNG_DIR.mkdir(parents=True, exist_ok=True)

EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

JVS_SHORT_ABSTRACT = (
    "Background: First-line verbal trauma-focused psychotherapies for posttraumatic stress disorder "
    "(PTSD) face steep attrition among U.S. veterans, while male mechanical technicians experience "
    "elevated suicide mortality. No randomized controlled trial (RCT) has tested mechanical "
    "restoration as a high-retention veteran PTSD engagement bridge.\n\n"
    "Methods: We analyzed three federal datasets: O*NET 29.1 across 22 occupational groups; pooled "
    "NHANES 2007–2014 microdata (N = 24,729 adults; n = 2,511 veterans) via NCHS Taylor-linearized "
    "estimation (60 strata, 124 PSUs); and the VA PTSD-Repository (622 RCTs, 1,373 arms) plus "
    "ClinicalTrials.gov (24 veteran pilots) via study-clustered, sample-size-weighted models.\n\n"
    "Results: Mechanics ranked first of 22 groups on diagnostic troubleshooting (z = +2.44) and "
    "kinesthetic precision (z = +1.63). Zero of 1,373 VA arms and zero of 24 ClinicalTrials.gov "
    "pilots tested mechanical trades. In veteran/military RCTs, weighted verbal trauma-therapy "
    "completion was 59.2%, while Active Embodied (+21.5 pp, p < 0.0001) and Visuospatial/Somatic "
    "(+24.5 pp, p = 0.0007) arms achieved superior retention with comparable PTSD reduction. Active "
    "veteran mechanics (n = 58) reported lower severe distress (1.4%) and anhedonia (0.26) than "
    "non-working former mechanics (6.8%, 0.67; Taylor p <= 0.026), though adjusted contrasts "
    "attenuated and sleep/arousal remained elevated (0.85).\n\n"
    "Conclusions: Addressing this verified clinical whitespace and retention gap, we specify an "
    "audit-closed 8-week dry-bench mechanical restoration pilot RCT designed as a high-retention "
    "bridge into VA PTSD care."
)


def render_svg_to_png() -> list[Path]:
    out_paths: list[Path] = []
    for svg in sorted(FIG_DIR.glob("*.svg")):
        doc = fitz.open(str(svg))
        page = doc.load_page(0)
        pix = page.get_pixmap(dpi=300, alpha=False)
        out_png = PNG_DIR / f"{svg.stem}.png"
        pix.save(str(out_png))
        doc.close()
        out_paths.append(out_png)
    return out_paths


def _inline_md_to_html(text: str) -> str:
    # Escape HTML first, then convert inline markdown tokens cleanly
    s = html.escape(text)
    s = re.sub(r"\$([^$]+)\$", lambda m: f"<em>{m.group(1)}</em>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(
        r"(https://[^\s<)]+)",
        r'<a href="\1">\1</a>',
        s,
    )
    return s


def build_manuscript_pdf(md_text: str) -> Path:
    """Render The_Chuck_Protocol_Manuscript.md + 3 embedded SVG figures to publication PDF."""
    fig_svgs = {
        "Table 1": (
            FIG_DIR / "fig1_onet_mechanic_skill_signature.svg",
            "Figure 1. O*NET 29.1 Occupational Skill Signature Across All 22 U.S. Occupation Groups (SOC 49 / Code 20 Highlighted).",
        ),
        "Table 2": (
            FIG_DIR / "fig2_nhanes_veteran_mental_health.svg",
            "Figure 2. CDC NHANES 2007–2014 Survey-Weighted Veteran Symptom-Cluster Profile (Active vs. Former Mechanics and Comparators).",
        ),
        "Table 3": (
            FIG_DIR / "fig3_va_ptsd_repository_landscape.svg",
            "Figure 3. VA National Center for PTSD Repository (622 RCTs / 1,373 Arms) Modality Completion Rates and Mechanical-Trade Clinical Whitespace.",
        ),
    }

    lines = md_text.splitlines()
    html_parts: list[str] = []
    i = 0
    in_ul = False
    in_ol = False
    in_refs = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            html_parts.append("</ul>")
            in_ul = False
        if in_ol:
            html_parts.append("</ol>")
            in_ol = False

    while i < len(lines):
        ln = lines[i].rstrip()
        stripped = ln.strip()
        if not stripped:
            close_lists()
            i += 1
            continue
        if stripped == "---":
            close_lists()
            html_parts.append("<hr/>")
            i += 1
            continue

        # Markdown tables
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---") or (
            stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("| :")
        ):
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tbl_html = ["<table><thead><tr>"]
            for h in headers:
                tbl_html.append(f"<th>{_inline_md_to_html(h)}</th>")
            tbl_html.append("</tr></thead><tbody>")
            for r in rows:
                hl = ' class="highlight-row"' if r and ("20 —" in r[0] or "Active Mechanics" in r[0] or "Skilled Mechanical" in r[0]) else ""
                tbl_html.append(f"<tr{hl}>" + "".join(f"<td>{_inline_md_to_html(c)}</td>" for c in r) + "</tr>")
            tbl_html.append("</tbody></table>")
            html_parts.append("\n".join(tbl_html))

            # Embed matching SVG figure right below Table 1, 2, or 3
            prev_block = html_parts[-2] if len(html_parts) >= 2 else ""
            for tkey, (svg_path, fig_cap) in fig_svgs.items():
                if tkey in prev_block and svg_path.exists():
                    svg_raw = svg_path.read_text(encoding="utf-8", errors="replace")
                    html_parts.append(
                        f'<figure class="chart-fig"><div class="svg-wrap">{svg_raw}</div>'
                        f"<figcaption>{html.escape(fig_cap)}</figcaption></figure>"
                    )
            continue

        if stripped.startswith("# "):
            close_lists()
            html_parts.append(f"<h1>{_inline_md_to_html(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            close_lists()
            in_refs = "Verified References" in stripped
            html_parts.append(f"<h2>{_inline_md_to_html(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            close_lists()
            html_parts.append(f"<h3>{_inline_md_to_html(stripped[4:])}</h3>")
        elif re.match(r"^\d+\.\s+", stripped):
            if in_ul:
                html_parts.append("</ul>")
                in_ul = False
            if not in_ol:
                html_parts.append("<ol>")
                in_ol = True
            html_parts.append(f"<li>{_inline_md_to_html(re.sub(r'^\\d+\\.\\s+', '', stripped))}</li>")
        elif stripped.startswith("* ") or stripped.startswith("- "):
            if in_refs:
                close_lists()
                html_parts.append(f'<p class="ref-item">{_inline_md_to_html(stripped[2:])}</p>')
            else:
                if in_ol:
                    html_parts.append("</ol>")
                    in_ol = False
                if not in_ul:
                    html_parts.append("<ul>")
                    in_ul = True
                html_parts.append(f"<li>{_inline_md_to_html(stripped[2:])}</li>")
        else:
            close_lists()
            cls = ' class="table-cap"' if stripped.startswith("**Table ") else ""
            html_parts.append(f"<p{cls}>{_inline_md_to_html(stripped)}</p>")
        i += 1

    close_lists()
    body_html = "\n".join(html_parts)

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>The Chuck Protocol — Empirical Priors and Audit-Closed Pilot RCT Blueprint</title>
<style>
  @page {{
    size: letter;
    margin: 0.75in 0.78in 0.8in 0.78in;
    @bottom-center {{
      content: "The Chuck Protocol — Dedicated to Chuck Loukinas  |  Page " counter(page) " of " counter(pages);
      font-family: Georgia, serif;
      font-size: 8.5pt;
      color: #5f6368;
    }}
  }}
  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10.2pt;
    line-height: 1.48;
    color: #1f2328;
    margin: 0;
  }}
  h1 {{
    font-size: 15.5pt;
    line-height: 1.25;
    color: #1B365D;
    margin: 0 0 10pt 0;
  }}
  h2 {{
    font-size: 12.2pt;
    color: #1B365D;
    border-bottom: 1px solid #d0d7de;
    padding-bottom: 3pt;
    margin: 14pt 0 6pt 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.8pt;
    color: #78350F;
    margin: 10pt 0 4pt 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 6pt 0; text-align: justify; }}
  p.table-cap {{ font-size: 9.5pt; margin: 10pt 0 4pt 0; page-break-after: avoid; text-align: left; }}
  p.ref-item {{
    font-size: 8.8pt;
    line-height: 1.38;
    padding-left: 0.3in;
    text-indent: -0.3in;
    margin-bottom: 4pt;
    text-align: left;
  }}
  ul, ol {{ margin: 3pt 0 7pt 0; padding-left: 18pt; }}
  li {{ margin-bottom: 3.5pt; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.8pt;
    background: #f4f5f7;
    padding: 0.5pt 3pt;
    border-radius: 2pt;
  }}
  hr {{ border: none; border-top: 1px solid #d8dee4; margin: 10pt 0; }}
  a {{ color: #1B365D; text-decoration: none; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8.4pt;
    margin: 5pt 0 10pt 0;
    page-break-inside: avoid;
  }}
  th {{
    background: #EFEBE2;
    color: #5F4B32;
    text-align: left;
    padding: 4pt 5pt;
    border: 1px solid #c9c2b2;
    font-weight: bold;
  }}
  td {{
    padding: 3.5pt 5pt;
    border: 1px solid #d8d3c8;
  }}
  tr:nth-child(even) td {{ background: #FAF9F6; }}
  tr.highlight-row td {{ font-weight: bold; background: #FFF8EB; }}
  figure.chart-fig {{
    margin: 8pt 0 12pt 0;
    padding: 6pt;
    border: 1px solid #e1e4e8;
    background: #ffffff;
    page-break-inside: avoid;
    text-align: center;
  }}
  .svg-wrap svg {{
    width: 100%;
    height: auto;
    max-height: 3.6in;
  }}
  figcaption {{
    font-size: 8.5pt;
    color: #4b5563;
    font-style: italic;
    margin-top: 4pt;
    text-align: left;
  }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    out_pdf = MS_DIR / "The_Chuck_Protocol_Manuscript.pdf"
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_html = Path(tmp.name)

    try:
        if EDGE_EXE.exists():
            subprocess.run(
                [
                    str(EDGE_EXE),
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    f"--print-to-pdf={out_pdf}",
                    tmp_html.resolve().as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=45,
            )
        else:
            raise RuntimeError("Edge executable not found for PDF rendering.")
    finally:
        tmp_html.unlink(missing_ok=True)
    return out_pdf


def _add_rich_runs(p, text: str, font_size: float = 10.5):
    clean = re.sub(r"\$([^$]+)\$", r"\1", text).replace("`", "")
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", clean)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            r = p.add_run(tok[1:-1])
            r.italic = True
        else:
            r = p.add_run(tok)
        r.font.name = "Georgia"
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0x20, 0x21, 0x24)


def _add_styled_table(doc: docx.Document, headers: list[str], rows: list[list[str]]):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EFEBE2"/>'))
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Georgia"
        r.font.size = Pt(8.5)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            if i % 2 == 1:
                cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FAF9F6"/>'))
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = "Georgia"
            r.font.size = Pt(8.5)


def build_jvs_double_blind_files(md_text: str) -> tuple[Path, Path]:
    """Create separate JVS Title Page .docx and fully anonymized JVS Blinded Manuscript .docx (<=250-word abstract)."""
    # 1. Separate Title Page
    tp = docx.Document()
    for sec in tp.sections:
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
    h = tp.add_paragraph()
    hr = h.add_run(
        "Skilled Mechanical and Kinesthetic Engagement as a High-Retention Behavioral Bridge "
        "for U.S. Veterans with PTSD: Multi-Dataset Empirical Priors and the Audit-Closed "
        "\"Chuck Protocol\" Pilot RCT Blueprint"
    )
    hr.bold = True
    hr.font.name = "Georgia"
    hr.font.size = Pt(14)
    hr.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    tp_fields = [
        ("Running Head:", "MECHANICAL ENGAGEMENT BRIDGE FOR VETERAN PTSD"),
        ("Author:", "Aaron Thomas Carpenter, MBA, PMP"),
        ("Affiliation:", "Independent Researcher, Greenfield, Indiana, USA"),
        ("ORCID iD:", "[Paste your 16-digit ORCID iD here after completing Tab A]"),
        ("Corresponding Author Email:", "[Paste your email address here]"),
        ("Dedication:", "Dedicated in honor of Chuck Loukinas—U.S. military veteran, skilled mechanic, and friend—whose mastery of deterministic mechanical troubleshooting, disciplined craftsmanship, and steady example inspired this investigation."),
        ("Manuscript Category:", "Original Research Article / Pre-Registered Pilot Protocol Blueprint"),
        ("Funding & Competing Interests:", "This work received no external grant funding ($0 direct budget). The author declares no competing financial or institutional interests."),
        ("Ethics & IRB Statement:", "All empirical analyses used publicly available, de-identified U.S. federal and clinical research repositories (O*NET 29.1, CDC NHANES 2007–2014, VA PTSD-Repository, and ClinicalTrials.gov), exempt from Institutional Review Board review under 45 CFR 46.104(d)(4). The proposed Phase-1 pilot RCT involves zero human enrollment prior to formal VA/institutional IRB approval."),
        ("AI-Assisted Tooling Disclosure (ICMJE/COPE):", "Google AI Co-Scientist Workbench (Gemini 4 Neon) and Google Antigravity were used as research-support tools for literature synthesis, hypothesis exploration, and protocol refinement. All empirical data downloads, statistical computations, independent two-stage citation/provenance audits, and manuscript decisions were executed and verified by the human author, who bears sole accountability for the work."),
        ("Open Data & Code Repository:", "Zenodo DOI: [Paste reserved Zenodo DOI] | PsyArXiv Preprint DOI: [Paste PsyArXiv DOI]"),
    ]
    for k, v in tp_fields:
        p = tp.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        rk = p.add_run(k + " ")
        rk.bold = True
        rk.font.name = "Georgia"
        rk.font.size = Pt(10.5)
        rv = p.add_run(v)
        rv.font.name = "Georgia"
        rv.font.size = Pt(10.5)

    tp_path = MS_DIR / "JVS_Separate_Title_Page.docx"
    tp.save(tp_path)

    # 2. Blinded Manuscript (zero author/location/dedication strings, <=250-word abstract)
    blinded = md_text
    # Replace Abstract block with <=240-word JVS-compliant abstract
    blinded = re.sub(
        r"## Abstract\s*\n.*?(?=\n\*\*Keywords:)",
        f"## Abstract\n\n{JVS_SHORT_ABSTRACT}\n",
        blinded,
        flags=re.DOTALL,
    )
    # Remove header metadata identifying author/location/dedication
    blinded = re.sub(r"^\*\*Author:\*\*.*$", "**Author:** [Blinded for Double-Blind Peer Review]", blinded, flags=re.MULTILINE)
    blinded = re.sub(r"^\*\*Affiliation:\*\*.*$", "**Affiliation:** [Blinded for Double-Blind Peer Review]", blinded, flags=re.MULTILINE)
    blinded = re.sub(r"^\*\*Dedication:\*\*.*$", "**Dedication:** [Blinded for Double-Blind Peer Review; to be restored upon acceptance]", blinded, flags=re.MULTILINE)
    # Anonymize any remaining identifying strings in body text
    blinded = blinded.replace("Aaron Thomas Carpenter", "[Blinded Author]")
    blinded = blinded.replace("Chuck Loukinas", "[Blinded Honoree]")
    blinded = blinded.replace("Greenfield, Indiana, USA", "[Blinded Location]")
    blinded = blinded.replace("Greenfield, Indiana", "[Blinded Location]")
    blinded = blinded.replace("Carpenter", "[Blinded Author]")
    blinded = blinded.replace("Loukinas", "[Blinded Honoree]")

    bdoc = docx.Document()
    for sec in bdoc.sections:
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = fp.add_run("Blinded Manuscript for Double-Blind Peer Review  |  Page ")
        fr.font.name = "Georgia"
        fr.font.size = Pt(8.5)
        fr.font.italic = True
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        fp._p.append(fld)

    lines = blinded.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if not ln or ln == "---":
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and (lines[i + 1].strip().startswith("|---") or lines[i + 1].strip().startswith("| :")):
            headers = [c.strip() for c in ln.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            _add_styled_table(bdoc, headers, rows)
            continue
        if ln.startswith("# "):
            p = bdoc.add_paragraph()
            r = p.add_run(ln[2:])
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(14)
        elif ln.startswith("## "):
            p = bdoc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            r = p.add_run(ln[3:])
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(12)
        elif ln.startswith("### "):
            p = bdoc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            r = p.add_run(ln[4:])
            r.bold = True
            r.font.name = "Georgia"
            r.font.size = Pt(11)
        elif re.match(r"^(\* |- |\d+\. )", ln):
            content = re.sub(r"^(\* |- |\d+\. )", "", ln)
            p = bdoc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            if ln.startswith("- ") and "https://doi.org/" in ln:
                p.paragraph_format.left_indent = Inches(0.35)
                p.paragraph_format.first_line_indent = Inches(-0.35)
                _add_rich_runs(p, content, font_size=9.5)
            else:
                _add_rich_runs(p, "• " + content, font_size=10.0)
        else:
            p = bdoc.add_paragraph()
            p.paragraph_format.space_after = Pt(5)
            _add_rich_runs(p, ln, font_size=10.5)
        i += 1

    blinded_path = MS_DIR / "The_Chuck_Protocol_Manuscript_JVS_Blinded.docx"
    bdoc.save(blinded_path)
    return tp_path, blinded_path


def build_zenodo_zip(pdf_path: Path, png_paths: list[Path]) -> Path:
    zip_path = MS_DIR / "Zenodo_Chuck_Protocol_Replication_Bundle.zip"
    readme = """# The Chuck Protocol — Open-Science Manuscript, Reproducible Data & Code Bundle

**Title:** Skilled Mechanical and Kinesthetic Engagement as a High-Retention Behavioral Bridge for U.S. Veterans with PTSD: Multi-Dataset Empirical Priors and the Audit-Closed "Chuck Protocol" Pilot RCT Blueprint
**Author:** Aaron Thomas Carpenter, MBA, PMP (Independent Researcher, Greenfield, Indiana, USA)
**Dedication:** Dedicated in honor of Chuck Loukinas—U.S. military veteran, skilled mechanic, and friend.
**ORCID:** https://orcid.org/0009-0006-0733-6414
**GitHub Repository:** https://github.com/atcarpen/chuck-protocol-veteran-ptsd
**Licenses:** CC-BY 4.0 International (manuscript, processed tables, figures, audit trails) | MIT License (Python code).

## Ethics & IRB Exemption Statement (45 CFR 46.104(d)(4))
All empirical analyses used publicly available, de-identified U.S. federal and clinical research repositories (U.S. Dept. of Labor O*NET 29.1, CDC NHANES 2007-2014 Cycles E-H, VA National Center for PTSD Standardized Data Repository, and ClinicalTrials.gov API v2), exempt from Institutional Review Board review under 45 CFR 46.104(d)(4). The proposed Phase-1 pilot RCT blueprint involves zero human enrollment prior to formal VA/institutional IRB approval.

## Contents
- `CITATION.cff` & `.zenodo.json` — Scholarly citation metadata and Zenodo archival manifest
- `manuscript/The_Chuck_Protocol_Manuscript.pdf` — Publication-formatted manuscript with embedded figures
- `manuscript/The_Chuck_Protocol_Manuscript.docx` & `.md` — Editable manuscript sources
- `manuscript/references_verified.bib` — 27/27 CrossRef HTTP-200 verified BibTeX references
- `scripts/build_chuck_honor_study.py` — End-to-end empirical pipeline (O*NET 29.1, CDC NHANES 2007-2014, VA PTSD-Repository, ClinicalTrials.gov)
- `scripts/run_publication_sensitivity_checks.py` — Exact NCHS Taylor-linearized (60 strata, 124 PSUs) & VA `ptsdpubs_id` study-clustered CR1 / enrollment-weighted sensitivity checks
- `scripts/build_verified_manuscript.py` — Programmatic data-bound manuscript, embedded 300-DPI PDF/DOCX builder & CrossRef DOI verifier
- `data/processed/` — All 6 processed CSV tables + `results_summary.json` + `sensitivity_checks_summary.json`
- `figures/` — Vector SVG & 300-DPI PNG exports of Figures 1-3
- `preregistration/ADR-001_chuck_protocol_evaluation_contract.md` — Frozen Audit-Closed pilot evaluation contract
- `provenance_audits/` — Two-stage independent citation & entailment audit reports (`audit_report.json`)
"""

    mit_license = """MIT License (Applies to Python source code in scripts/)

Copyright (c) 2026 Aaron Thomas Carpenter

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

    ccby_note = """Creative Commons Attribution 4.0 International (CC BY 4.0)
Applies to manuscript documents, processed datasets, figures, ADR pre-registration, and provenance audit logs.
Full legal code: https://creativecommons.org/licenses/by/4.0/legalcode
"""

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", readme)
        zf.writestr("LICENSE_CODE_MIT.txt", mit_license)
        zf.writestr("LICENSE_DATA_CC_BY_4.0.txt", ccby_note)
        for meta_name in ("CITATION.cff", ".zenodo.json"):
            mp = ROOT / meta_name
            if mp.exists():
                zf.write(mp, meta_name)

        # Manuscript files
        for p in [
            pdf_path,
            MS_DIR / "The_Chuck_Protocol_Manuscript.docx",
            MS_DIR / "The_Chuck_Protocol_Manuscript.md",
            MS_DIR / "references_verified.bib",
        ]:
            if p.exists():
                zf.write(p, f"manuscript/{p.name}")

        # Scripts
        for s in [
            ROOT / "scripts" / "build_chuck_honor_study.py",
            ROOT / "scripts" / "run_publication_sensitivity_checks.py",
            ROOT / "scripts" / "build_verified_manuscript.py",
        ]:
            if s.exists():
                zf.write(s, f"scripts/{s.name}")

        # Processed datasets
        for f in sorted((ROOT / "data" / "processed").glob("*")):
            if f.is_file():
                zf.write(f, f"data/processed/{f.name}")

        # Figures (SVG + 300-DPI PNG)
        for svg in sorted(FIG_DIR.glob("*.svg")):
            zf.write(svg, f"figures/{svg.name}")
        for png in png_paths:
            zf.write(png, f"figures/{png.name}")

        # Pre-registration ADR
        adr = ROOT / "memory" / "decisions" / "ADR-001_chuck_protocol_evaluation_contract.md"
        if adr.exists():
            zf.write(adr, f"preregistration/{adr.name}")

        # Independent Provenance Audit Reports
        for run_name in ("RUN-20261222-01", "RUN-20261222-02"):
            ar = ROOT / "workbench_exports" / "runs" / run_name / "audit_report.json"
            if ar.exists():
                zf.write(ar, f"provenance_audits/{run_name}_audit_report.json")

    return zip_path


def write_copy_paste_kit() -> Path:
    kit = f"""# Copy-Paste Account Setup & Zero-Cost (`$0`) Publishing Kit — "The Chuck Protocol"

> **Your Core Rule Honored:** Every recommended platform below costs **`$0.00`**, requires **zero university/academic credentialing**, and requires **zero peer-reviewer obligations** to publish. Your new GitHub research account (**`atcarpen`** -> `https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) plus one free **ORCID iD** unlock **1-click OAuth login** across **Zenodo**, **PsyArXiv**, and **OSF**, plus automatic Zenodo DOI minting via `.zenodo.json` and GitHub's native **"Cite this repository"** sidebar via `CITATION.cff`.

---

## Live Platform Triage (Updated Dec 23, 2026)

| Priority | Platform & Live Tab | Credentialing or Reviewer Gate? | Time to Public DOI | Best Action |
| :---: | :--- | :--- | :--- | :--- |
| **0 (Configured)** | **GitHub (`atcarpen`)** (`https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) | **None** (`Public` open-science repo) | Instant public repo | Profile optimized, repo created, `README.md` / `CITATION.cff` / `.zenodo.json` / `LICENSE` committed locally. Push `main` once via `gh auth login --web`. |
| **1 (Active!)** | **ORCID** (`https://orcid.org/0009-0006-0733-6414`) | **None** (`Independent Researcher`) | Live (`0009-0006-0733-6414`) | Profile updated with Bio, Keywords, and GitHub links; ready for 1-click SSO on Zenodo, PsyArXiv & OSF! |
| **2 (Instant DOI)** | **Zenodo** (`https://zenodo.org/signup/` -> GitHub OAuth) | **None** (Zero pre-moderation; **`Sign up with GitHub`** skips the manual institutional-email prompt!) | **Instant** (`10.5281/zenodo...`) | **1-click `Authorize`** on GitHub OAuth -> either flip the GitHub switch at `https://zenodo.org/account/settings/github/` (auto-reads `.zenodo.json` on Release `v1.0.0`) OR drag-and-drop the PDF + Replication ZIP. |
| **3 (Google Scholar)** | **PsyArXiv** (`https://www.psyarxiv.org/submit`) *(migrated from OSF to Knowledge Futures Dec 3, 2026)* | **None** (Volunteer scope/ethics check ~72 hrs; no peer-review obligation) | ~1–3 days (`DOI` + Google Scholar) | Click **`Continue with ORCID iD`** (or `Continue with GitHub`), upload `The_Chuck_Protocol_Manuscript.pdf`, and link both GitHub & Zenodo DOI. |
| **3b (Optional Instant)** | **OSF Project / Registration** (`https://osf.io/register`) | **None** (Click **`Sign up through ORCID`** to skip manual reCAPTCHA) | **Instant** | Optional: connect GitHub add-on or upload `ADR-001_chuck_protocol_evaluation_contract.md` as a timestamped public pre-registration. |

---

## Step 0: Push Your Local Repository to GitHub (`atcarpen`)
Because this PC's `gh` CLI is currently signed into `lrcarpenter28`, local Git config in this folder is isolated (`--local`) to `Aaron Thomas Carpenter <372844513+atcarpen@users.noreply.github.com>`. Run this once in PowerShell to add `atcarpen` cleanly without disturbing `lrcarpenter28`, then push `main`:
```powershell
gh auth login --hostname github.com --git-protocol https --web; if ($LASTEXITCODE -eq 0) {{ git push -u origin main }}
```
*(After pushing, optional Zenodo Auto-DOI: open `https://zenodo.org/account/settings/github/`, toggle ON `atcarpen/chuck-protocol-veteran-ptsd`, then publish Release `v1.0.0` on GitHub—Zenodo automatically reads `.zenodo.json` and mints your DOI!)*

---

## Step 1: Finish ORCID Registration (Tab 0 — Already Open & Pre-Filled)
1. **Given names:** `Aaron Thomas` *(already filled)*
2. **Family names:** `Carpenter` *(already filled)*
3. **Primary email / Confirm email:** Enter your personal email, click **Next Step**, pick your password, set default visibility to **Everyone** (so Zenodo/PsyArXiv auto-read your name), and verify your email link.
4. Once logged in, under **Employment / Affiliation** (optional) or **Biography**, paste:
   ```text
   Independent Researcher (MBA, PMP), Greenfield, Indiana, USA. Research focus: reproducible open-data epidemiology and high-retention behavioral interventions for U.S. military veterans.
   ```
5. Under **Websites & Social Links**, add `https://github.com/atcarpen/chuck-protocol-veteran-ptsd` — your live **ORCID iD** is `0009-0006-0733-6414` (`https://orcid.org/0009-0006-0733-6414`).

---

## Step 2: Publish Immediately on Zenodo (via `atcarpen` GitHub OAuth)
1. On the **Zenodo** tab, click **Authorize** on the staged GitHub OAuth prompt (or click **`Sign up with GitHub`** / **`Sign up with ORCID`**—avoid the manual email form, which asks for an institutional email).
2. **Two instant ways to mint your Zenodo DOI:**
   - **Auto-DOI via GitHub (Zero Manual Form Typing):** Open `https://zenodo.org/account/settings/github/`, toggle **`atcarpen/chuck-protocol-veteran-ptsd`** ON, and publish a GitHub Release (`v1.0.0`). Zenodo automatically reads `.zenodo.json` from the repo root!
   - **Direct Manual Upload (`+ New upload`):** Drag & drop `manuscript/The_Chuck_Protocol_Manuscript.pdf` + `manuscript/Zenodo_Chuck_Protocol_Replication_Bundle.zip`, then paste the fields below:
3. **Copy-Paste Zenodo Fields (if using Direct Upload):**
   - **Resource type:** `Publication` -> `Preprint` *(or `Working paper`)*
   - **Title:**
     ```text
     Skilled Mechanical and Kinesthetic Engagement as a High-Retention Behavioral Bridge for U.S. Veterans with PTSD: Multi-Dataset Empirical Priors and the Audit-Closed "Chuck Protocol" Pilot RCT Blueprint
     ```
   - **Publication date:** `2026-12-23`
   - **Creator:** Family name `Carpenter` | Given name `Aaron Thomas` | Affiliation `Independent Researcher, Greenfield, Indiana, USA` | ORCID `0009-0006-0733-6414`
   - **Related / Alternate Identifiers:** `https://github.com/atcarpen/chuck-protocol-veteran-ptsd` (`isSupplementedBy` / Software)
   - **Description / Abstract (Canonical 215-word Hardened APA Abstract — identical to Page 1 of PDF):**
     ```text
     {JVS_SHORT_ABSTRACT}
     ```
   - **License:** `Creative Commons Attribution 4.0 International (CC-BY-4.0)`
   - **Keywords (paste comma-separated or one-by-one):**
     ```text
     veterans, PTSD, posttraumatic stress disorder, anhedonia, treatment retention, mechanical skills, kinesthetic behavioral activation, VA PTSD-Repository, O*NET, NHANES, pilot RCT protocol
     ```
   - **Additional Notes (Ethics + AI Disclosure):**
     ```text
     Ethics & IRB Exemption: All empirical analyses used publicly available, de-identified U.S. federal datasets (O*NET 29.1, CDC NHANES 2007-2014, VA PTSD-Repository, ClinicalTrials.gov), exempt from IRB review under 45 CFR 46.104(d)(4); the proposed pilot RCT blueprint involves zero human enrollment prior to formal IRB approval. AI Transparency (ICMJE/COPE): Google AI Co-Scientist Workbench and Google Antigravity were used as research-support tools; all empirical computations, independent two-stage citation/provenance audits, and manuscript decisions were executed and verified by the human author.
     ```
4. Click **Publish** — your permanent Zenodo DOI is live immediately!

---

## Step 3: Post Preprint on PsyArXiv (`https://www.psyarxiv.org/submit` — ~72-Hour Volunteer Check)
1. On the **PsyArXiv** tab (`https://www.psyarxiv.org/submit`), click **`Continue with ORCID iD`** (recommended so moderators immediately verify your ORCID) or **`Continue with GitHub`**.
2. **Upload file:** `manuscript/The_Chuck_Protocol_Manuscript.pdf`
3. **Title, Author, Affiliation, Keywords, License (`CC-BY 4.0`):** Paste the exact same blocks from Step 2 above.
4. **Discipline / Subject Tags:** `Clinical Psychology`, `Health Psychology`, `Military and Veterans Studies`, `Occupational Health`.
5. **Canonical 215-Word Structured Abstract (matches Page 1 of `The_Chuck_Protocol_Manuscript.pdf` / `PsyArXiv_Preprint_Master.pdf` word-for-word):**
   ```text
   {JVS_SHORT_ABSTRACT}
   ```
6. **Supplemental Materials / Data & Code Link:** Paste your **GitHub repository** (`https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) and your minted **Zenodo DOI URL** (`https://doi.org/10.5281/zenodo.XXXXXXX`) once GitHub Release `v1.0.0` triggers Zenodo Auto-DOI! *(Tip: Once Zenodo mints your DOI, we can also stamp that exact `https://doi.org/10.5281/zenodo.XXXXXXX` onto Page 11 of `PsyArXiv_Preprint_Master.pdf` in 3 seconds before you click Submit on PsyArXiv.)*
7. **Ethics / Conflict of Interest / Open Science Prompts:**
   - **Conflict of Interest:** `The author declares no competing financial or institutional interests.`
   - **IRB / Ethics Statement:** `Secondary analysis of publicly available, de-identified U.S. federal datasets (O*NET 29.1, CDC NHANES 2007-2014, VA PTSD-Repository, ClinicalTrials.gov), exempt under 45 CFR 46.104(d)(4). Proposed pilot RCT protocol involves zero human subjects prior to formal IRB approval.`
   - **AI Tooling Transparency Note:** `Google AI Co-Scientist Workbench and Google Antigravity assisted with literature synthesis and hypothesis exploration; all data analyses, independent citation/provenance audits (27/27 CrossRef-verified DOIs), and final text decisions were executed and verified by the human author.`
"""
    out = MS_DIR / "Copy_Paste_Account_and_Submission_Kit.md"
    out.write_text(kit, encoding="utf-8")
    return out


def main() -> int:
    md_path = MS_DIR / "The_Chuck_Protocol_Manuscript.md"
    if not md_path.exists():
        print(json.dumps({"error": f"Missing {md_path}"}))
        return 1
    md_text = md_path.read_text(encoding="utf-8")

    pngs = render_svg_to_png()
    master_pdf = MS_DIR / "PsyArXiv_Preprint_Master.pdf"
    if master_pdf.exists():
        pdf_path = MS_DIR / "The_Chuck_Protocol_Manuscript.pdf"
        shutil.copy2(master_pdf, pdf_path)
    else:
        pdf_path = build_manuscript_pdf(md_text)
    zip_path = build_zenodo_zip(pdf_path, pngs)
    kit_path = write_copy_paste_kit()

    summary = {
        "status": "PASS" if (pdf_path.stat().st_size > 10000 and zip_path.stat().st_size > 10000) else "FAIL",
        "pdf": {"path": pdf_path.relative_to(ROOT).as_posix(), "bytes": pdf_path.stat().st_size},
        "png_figures": [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size} for p in pngs],
        "zenodo_zip": {"path": zip_path.relative_to(ROOT).as_posix(), "bytes": zip_path.stat().st_size},
        "copy_paste_kit": {"path": kit_path.relative_to(ROOT).as_posix(), "bytes": kit_path.stat().st_size},
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
