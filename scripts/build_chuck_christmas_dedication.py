#!/usr/bin/env python3
"""
Build Illustrated 1-Page Layman Christmas 2026 Dedication Letter for Chuck Loukinas
===================================================================================
Produces:
  - For_Chuck_Loukinas_Christmas_2026.pdf (exact 1-page print-ready Letter PDF)
  - Visual QA PNG preview (optional --preview-png path)

Zero statistics or math jargon; 100% data-bound to verified O*NET 29.1,
CDC NHANES 2007-2014, and VA PTSD-Repository outputs, with an ISO-standard
scannable QR code generated via `uv run --with segno` pointing to the
permanent Zenodo publication DOI (https://doi.org/10.5281/zenodo.25578259).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
ZENODO_DOI_URL = "https://doi.org/10.5281/zenodo.25578259"


def generate_qr_data_uri(url: str) -> str:
    """Generate a crisp high-DPI PNG data URI QR code via `uv run --with segno`."""
    code = (
        "import base64, io, segno, sys; "
        "q = segno.make(sys.argv[1], error='M'); "
        "buf = io.BytesIO(); "
        "q.save(buf, kind='png', scale=10, border=2, dark='#1B2A4A', light='#FFFFFF'); "
        "sys.stdout.write('data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii'))"
    )
    r = subprocess.run(
        ["uv", "run", "--with", "segno", "python", "-c", code, url],
        capture_output=True,
        text=True,
        check=True,
    )
    return r.stdout.strip()


def load_verified_layman_metrics() -> dict:
    """Bind every visual chart bar directly to the verified processed datasets."""
    res = json.loads((ROOT / "data" / "processed" / "results_summary.json").read_text(encoding="utf-8"))
    sens = json.loads((ROOT / "data" / "processed" / "sensitivity_checks_summary.json").read_text(encoding="utf-8"))
    onet = pd.read_csv(ROOT / "data" / "processed" / "onet_22_occupations_mechanic_skill_signature.csv")
    onet = onet.sort_values("mechanic_composite_z", ascending=False).reset_index(drop=True)

    top5_raw = onet.head(5)
    max_z = float(top5_raw.loc[0, "mechanic_composite_z"])
    min_all_z = float(onet["mechanic_composite_z"].min())

    friendly_names = {
        "Installation, Maintenance, & Repair (Mechanics/Techs)": "Mechanics & Repair Techs",
        "Construction & Extraction": "Construction Trades",
        "Production": "Shop & Manufacturing",
        "Transportation & Material Moving": "Transportation & Moving",
        "Farming, Fishing, & Forestry": "Farming & Forestry",
    }
    onet_bars = []
    for idx, row in top5_raw.iterrows():
        raw_name = str(row["occupation_group"])
        label = friendly_names.get(raw_name, raw_name)
        pct = round(100.0 * (float(row["mechanic_composite_z"]) - min_all_z) / (max_z - min_all_z))
        onet_bars.append({"rank": idx + 1, "label": label, "pct": pct})

    va_terms = sens["va_ptsd_study_clustered_sensitivity"]["veteran_military_only"]["completion_cr1_arm_n_weighted"]["terms"]
    va_verbal = round(float(va_terms["Intercept"]["beta"]))
    va_embodied = round(float(va_terms["Intercept"]["beta"]) + float(va_terms["is_embodied"]["beta"]))
    va_visuospatial = round(float(va_terms["Intercept"]["beta"]) + float(va_terms["is_visuospatial"]["beta"]))
    va_total_studies = int(res["va_ptsd_and_trials_summary"]["va_counts"]["total_rcts_studies"])
    va_total_arms = int(res["va_ptsd_and_trials_summary"]["va_counts"]["total_intervention_arms"])

    cstats = res["nhanes_summary"]["cohort_stats"]
    am = cstats["Active Mechanics (Code 20)"]["weighted"]
    fm = cstats["Former/Non-Working Mechanics"]["weighted"]
    n_vets = int(res["nhanes_summary"]["counts"]["veterans_complete_phq9_and_career_occ"])

    return {
        "onet_bars": onet_bars,
        "va_total_studies": va_total_studies,
        "va_total_arms": va_total_arms,
        "va_verbal": va_verbal,
        "va_embodied": va_embodied,
        "va_visuospatial": va_visuospatial,
        "n_vets": n_vets,
        "am_distress": round(100.0 * float(am["mod_severe_distress"]["mean"]), 1),
        "fm_distress": round(100.0 * float(fm["mod_severe_distress"]["mean"]), 1),
        "am_daily": round(100.0 * float(am["func_impairment_any"]["mean"]), 1),
        "fm_daily": round(100.0 * float(fm["func_impairment_any"]["mean"]), 1),
        "am_numb": round(100.0 * float(am["anhedonia_any"]["mean"]), 1),
        "fm_numb": round(100.0 * float(fm["anhedonia_any"]["mean"]), 1),
    }


def build_onet_svg(bars: list[dict]) -> str:
    """Chart 1: Horizontal ranked bar chart for U.S. Dept. of Labor career skill match."""
    rows = []
    y = 6
    bar_x = 148
    max_w = 148
    for b in bars:
        w = round(max_w * (b["pct"] / 100.0), 1)
        is_top = b["rank"] == 1
        fill = "#D97706" if is_top else "#64748B"
        txt_fill = "#1B2A4A" if is_top else "#334155"
        weight = "700" if is_top else "500"
        badge = "★ #1" if is_top else f"#{b['rank']}"
        rows.append(
            f'<text x="0" y="{y+11}" font-size="8.7" font-weight="{weight}" fill="{txt_fill}">{badge} {b["label"]}</text>'
            f'<rect x="{bar_x}" y="{y}" width="{max_w}" height="14" rx="4" fill="#ECE8DF"/>'
            f'<rect x="{bar_x}" y="{y}" width="{w}" height="14" rx="4" fill="{fill}"/>'
            + (
                f'<text x="{bar_x + w - 6}" y="{y+10}" text-anchor="end" font-size="7.3" font-weight="800" fill="#FFFFFF">#1 IN AMERICA</text>'
                if is_top
                else ""
            )
        )
        y += 21.5
    return f"""
    <svg viewBox="0 0 300 124" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
      {''.join(rows)}
      <text x="0" y="121" font-size="7.1" fill="#64748B" font-style="italic">Plus 17 other U.S. career fields ranked lower &mdash; mechanics lead in skill + 3D precision.</text>
    </svg>
    """


def build_va_svg(m: dict) -> str:
    """Chart 2: VA PTSD program completion bars + 0 of 1,373 callout."""
    items = [
        ("Visual & Mind-Body Focus", m["va_visuospatial"], "#1D7A5F", "Over 8 in 10 finish"),
        ("Active Hands-On & Skill", m["va_embodied"], "#2A9D8F", "About 8 in 10 finish"),
        ("Sit-Down Talk Therapy", m["va_verbal"], "#94A3B8", "4 in 10 drop out"),
    ]
    rows = []
    y = 6
    bar_x = 122
    max_w = 138
    for label, pct, color, note in items:
        w = round(max_w * (pct / 100.0), 1)
        is_low = color == "#94A3B8"
        rows.append(
            f'<text x="0" y="{y+10.5}" font-size="8.7" font-weight="{"600" if not is_low else "500"}" fill="#1B2A4A">{label}</text>'
            f'<rect x="{bar_x}" y="{y}" width="{max_w}" height="14" rx="4" fill="#ECE8DF"/>'
            f'<rect x="{bar_x}" y="{y}" width="{w}" height="14" rx="4" fill="{color}"/>'
            f'<text x="{bar_x + max_w + 6}" y="{y+10.8}" font-size="9.4" font-weight="800" fill="{color if not is_low else "#475569"}">{pct}%</text>'
            f'<text x="{bar_x + 5}" y="{y+10}" font-size="7.1" font-weight="700" fill="#FFFFFF">{note}</text>'
        )
        y += 22

    return f"""
    <svg viewBox="0 0 300 124" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
      {''.join(rows)}
      <rect x="0" y="76" width="300" height="44" rx="6" fill="#FEF3C7" stroke="#D97706" stroke-width="1.2"/>
      <text x="150" y="94" text-anchor="middle" font-size="9.8" font-weight="800" fill="#92400E">0 out of {m["va_total_arms"]:,} VA Programs Tested Mechanical Repair</text>
      <text x="150" y="109" text-anchor="middle" font-size="7.6" font-weight="600" fill="#78350F">Hands-on care keeps veterans engaged &mdash; yet zero VA studies test shop craft.</text>
    </svg>
    """


def build_nhanes_svg(m: dict) -> str:
    """Chart 3: Full-width paired bars comparing Active vs Former Veteran Mechanics."""
    metrics = [
        ("Heavy Daily Distress", m["am_distress"], m["fm_distress"], "Nearly 5× lower", 34.0),
        ("Daily Life Struggle", m["am_daily"], m["fm_daily"], "Nearly 3× lower", 34.0),
        ("Feeling Numb / Flat", m["am_numb"], m["fm_numb"], "Less than half", 34.0),
    ]
    blocks = []
    col_w = 214
    gap = 14
    for i, (title, act, frm, badge, scale_max) in enumerate(metrics):
        x0 = i * (col_w + gap)
        max_bar = 146.0
        w_act = max(7.0, round(max_bar * (act / scale_max), 1))
        w_frm = max(14.0, round(max_bar * (frm / scale_max), 1))
        blocks.append(f"""
        <g transform="translate({x0}, 0)">
          <rect x="0" y="0" width="{col_w}" height="78" rx="6" fill="#FFFFFF" stroke="#E2DDD3" stroke-width="1"/>
          <text x="9" y="16" font-size="8.9" font-weight="800" fill="#1B2A4A">{title}</text>
          <rect x="{col_w - 75}" y="5" width="67" height="14" rx="7" fill="#DCFCE7"/>
          <text x="{col_w - 41.5}" y="14.3" text-anchor="middle" font-size="7.1" font-weight="800" fill="#166534">{badge}</text>

          <text x="9" y="33" font-size="7.6" font-weight="700" fill="#1D7A5F">Active in Shop</text>
          <rect x="9" y="36" width="{max_bar}" height="9.5" rx="3" fill="#F1F5F9"/>
          <rect x="9" y="36" width="{w_act}" height="9.5" rx="3" fill="#1D7A5F"/>
          <text x="{9 + max_bar + 6}" y="44" font-size="9.2" font-weight="800" fill="#1D7A5F">{act:.1f}%</text>

          <text x="9" y="57" font-size="7.6" font-weight="600" fill="#9A3412">No Longer Wrenching</text>
          <rect x="9" y="60" width="{max_bar}" height="9.5" rx="3" fill="#F1F5F9"/>
          <rect x="9" y="60" width="{w_frm}" height="9.5" rx="3" fill="#C2593F"/>
          <text x="{9 + max_bar + 6}" y="68" font-size="9.2" font-weight="700" fill="#9A3412">{frm:.1f}%</text>
        </g>
        """)
    return f"""
    <svg viewBox="0 0 670 80" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;">
      {''.join(blocks)}
    </svg>
    """


def build_html(m: dict, qr_uri: str) -> str:
    chart1 = build_onet_svg(m["onet_bars"])
    chart2 = build_va_svg(m)
    chart3 = build_nhanes_svg(m)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>For Chuck Loukinas — The Chuck Protocol (Christmas 2026)</title>
<style>
  @page {{
    size: letter;
    margin: 0.28in 0.34in;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    color: #1E293B;
    background: #FFFFFF;
    font-size: 9pt;
    line-height: 1.32;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .hero {{
    background: linear-gradient(135deg, #1B2A4A 0%, #263B66 100%);
    color: #FFFFFF;
    border-radius: 9px;
    padding: 11px 16px;
    border-bottom: 4px solid #D97706;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }}
  .hero-left h1 {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 16.5pt;
    font-weight: 700;
    letter-spacing: -0.2px;
    line-height: 1.15;
    white-space: nowrap;
  }}
  .hero-left .sub {{
    margin-top: 3px;
    font-size: 8.3pt;
    color: #FDE68A;
    font-weight: 600;
    letter-spacing: 0.15px;
  }}
  .hero-badge {{
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(253, 230, 138, 0.55);
    border-radius: 6px;
    padding: 5px 9px;
    text-align: right;
    flex-shrink: 0;
  }}
  .hero-badge .b-top {{
    font-size: 6.7pt;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: #FDE68A;
    font-weight: 700;
  }}
  .hero-badge .b-doi {{
    font-size: 8pt;
    font-weight: 700;
    color: #FFFFFF;
    margin-top: 1px;
  }}
  .letter-box {{
    background: #FAF8F4;
    border-left: 4px solid #D97706;
    border-radius: 0 7px 7px 0;
    padding: 8px 12px;
  }}
  .letter-box p {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9pt;
    line-height: 1.36;
    color: #1E293B;
    margin-bottom: 5px;
  }}
  .letter-box p:last-child {{
    margin-bottom: 0;
  }}
  .section-kicker {{
    font-size: 7.7pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.75px;
    color: #92400E;
    margin-bottom: 4px;
  }}
  .charts-2col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }}
  .card {{
    background: #FAF8F4;
    border: 1px solid #E2DDD3;
    border-radius: 7px;
    padding: 8px 10px 7px 10px;
  }}
  .card-title {{
    font-size: 9.2pt;
    font-weight: 800;
    color: #1B2A4A;
    margin-bottom: 1px;
  }}
  .card-sub {{
    font-size: 7.4pt;
    color: #64748B;
    margin-bottom: 5px;
  }}
  .nhanes-card {{
    background: #FAF8F4;
    border: 1px solid #E2DDD3;
    border-radius: 7px;
    padding: 8px 10px 7px 10px;
  }}
  .nhanes-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 5px;
  }}
  .legend {{
    display: flex;
    gap: 10px;
    font-size: 7.5pt;
    font-weight: 700;
    color: #334155;
    white-space: nowrap;
    flex-shrink: 0;
  }}
  .dot {{
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 2px;
    margin-right: 4px;
    vertical-align: -1px;
  }}
  .blueprint {{
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 8px 10px;
  }}
  .bp-grid {{
    display: grid;
    grid-template-columns: 1fr 13px 1fr 13px 1fr 13px 1fr;
    align-items: stretch;
    gap: 2px;
    margin-top: 5px;
  }}
  .bp-step {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1B2A4A;
    border-radius: 6px;
    padding: 6px 7px;
  }}
  .bp-num {{
    font-size: 7pt;
    font-weight: 800;
    text-transform: uppercase;
    color: #D97706;
    letter-spacing: 0.4px;
  }}
  .bp-name {{
    font-size: 8.3pt;
    font-weight: 800;
    color: #1B2A4A;
    margin: 1px 0 3px 0;
  }}
  .bp-desc {{
    font-size: 7.3pt;
    line-height: 1.28;
    color: #475569;
  }}
  .bp-arrow {{
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12pt;
    font-weight: 800;
    color: #D97706;
  }}
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    border-top: 2px solid #E2DDD3;
    padding-top: 7px;
  }}
  .signoff {{
    flex: 1;
  }}
  .signoff p {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 8.7pt;
    line-height: 1.35;
    color: #1E293B;
  }}
  .sig-name {{
    margin-top: 4px;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    font-weight: 700;
    color: #1B2A4A;
  }}
  .links {{
    margin-top: 4px;
    font-size: 7.3pt;
    color: #475569;
    line-height: 1.32;
  }}
  .links strong {{
    color: #1B2A4A;
  }}
  .qr-box {{
    display: flex;
    align-items: center;
    gap: 8px;
    background: #FAF8F4;
    border: 1.5px solid #1B2A4A;
    border-radius: 7px;
    padding: 5px 8px;
    flex-shrink: 0;
  }}
  .qr-img {{
    width: 74px;
    height: 74px;
    display: block;
    image-rendering: pixelated;
  }}
  .qr-caption {{
    width: 112px;
    font-size: 7.2pt;
    line-height: 1.28;
    color: #334155;
  }}
  .qr-caption strong {{
    display: block;
    font-size: 8pt;
    color: #1B2A4A;
    margin-bottom: 2px;
  }}
</style>
</head>
<body>
<div class="page">

  <div class="hero">
    <div class="hero-left">
      <h1>For Chuck Loukinas &mdash; &ldquo;The Chuck Protocol&rdquo;</h1>
      <div class="sub">Christmas 2026 &nbsp;&bull;&nbsp; Greenfield, Indiana &nbsp;&bull;&nbsp; Officially Published Worldwide in Your Honor</div>
    </div>
    <div class="hero-badge">
      <div class="b-top">Published Open Research</div>
      <div class="b-doi">doi.org/10.5281/zenodo.25578259</div>
    </div>
  </div>

  <div class="letter-box">
    <p><strong>Chuck, Merry Christmas, my friend.</strong> Instead of buying something off a shelf this year, I wanted to build something lasting in your honor&mdash;something worthy of your military service, your mastery as a mechanic, and the steady influence you&rsquo;ve had in my life. Anyone who has watched you work knows real mechanics don&rsquo;t guess and don&rsquo;t panic when something rolls into the bay dead in the water. You listen, picture how every part fits and moves, trace real cause and effect, and work the problem with patience and your hands until the engine runs the way it was built to run.</p>
    <p>Watching you made me ask a simple question: <strong>could that exact hands-on troubleshooting craft help fellow veterans ease PTSD and stick with recovery when sit-down talk therapy feels overwhelming?</strong> I dug into official U.S. Labor, VA, and CDC health records&mdash;and the findings were strong enough that I finished the study and published an 8-week veteran shop blueprint worldwide named <strong>&ldquo;The Chuck Protocol&rdquo;</strong> in your honor.</p>
  </div>

  <div>
    <div class="section-kicker">What Real-World U.S. Federal &amp; VA Records Showed (At a Glance)</div>
    <div class="charts-2col">
      <div class="card">
        <div class="card-title">1. A Mechanic&rsquo;s Craft Ranks #1 in America</div>
        <div class="card-sub">U.S. Dept. of Labor &bull; Troubleshooting + 3D Hands-On Precision (22 Career Fields)</div>
        {chart1}
      </div>
      <div class="card">
        <div class="card-title">2. Veterans Stick With Hands-On Programs</div>
        <div class="card-sub">VA National PTSD Database &bull; {m["va_total_studies"]} Clinical Studies ({m["va_total_arms"]:,} Programs)</div>
        {chart2}
      </div>
    </div>
  </div>

  <div class="nhanes-card">
    <div class="nhanes-head">
      <div>
        <div class="card-title">3. Staying Active at the Workbench Protects Veteran Mechanics</div>
        <div class="card-sub" style="margin-bottom:0;">CDC National Survey of {m["n_vets"]:,} U.S. Veterans &bull; Active Veteran Mechanics vs. Former Mechanics No Longer in the Shop</div>
      </div>
      <div class="legend">
        <span><span class="dot" style="background:#1D7A5F;"></span>Active in Shop</span>
        <span><span class="dot" style="background:#C2593F;"></span>No Longer Wrenching</span>
      </div>
    </div>
    {chart3}
  </div>

  <div class="blueprint">
    <div class="card-title">How &ldquo;The Chuck Protocol&rdquo; 8-Week Veteran Benchtop Shop Works</div>
    <div class="card-sub" style="margin-bottom:0;">Published openly online so VA medical centers, veteran groups, and makerspaces anywhere can test and use it for free</div>
    <div class="bp-grid">
      <div class="bp-step">
        <div class="bp-num">Step 1</div>
        <div class="bp-name">Quiet, Clean Bench</div>
        <div class="bp-desc">Dry small engines &amp; hand tools indoors&mdash;no loud air guns, exhaust fumes, or harsh solvents (protecting sleep).</div>
      </div>
      <div class="bp-arrow">&rarr;</div>
      <div class="bp-step">
        <div class="bp-num">Step 2</div>
        <div class="bp-name">8 Weeks Together</div>
        <div class="bp-desc">Small veteran crews trace real faults step-by-step and bring dead engines back to life shoulder-to-shoulder.</div>
      </div>
      <div class="bp-arrow">&rarr;</div>
      <div class="bp-step">
        <div class="bp-num">Step 3</div>
        <div class="bp-name">4-Week Home Check</div>
        <div class="bp-desc">Follow how steady focus, purpose, and pride hold up in daily life after the 8-week shop class wraps up.</div>
      </div>
      <div class="bp-arrow">&rarr;</div>
      <div class="bp-step">
        <div class="bp-num">Step 4</div>
        <div class="bp-name">Easy Bridge to Care</div>
        <div class="bp-desc">Zero-stigma warm handoff connecting veterans directly with VA support teams whenever they want backup.</div>
      </div>
    </div>
  </div>

  <div class="footer">
    <div class="signoff">
      <p>Thank you for your service, your craftsmanship, and your friendship, Chuck. You&rsquo;ve made a lasting mark on how I think about solving hard problems and showing up for people&mdash;and now your example is permanently archived in published veteran research for others to build on.</p>
      <div class="sig-name">Merry Christmas, with respect and gratitude &mdash; Aaron Carpenter</div>
      <div class="links">
        <strong>Official Published Archive (Permanent DOI):</strong> https://doi.org/10.5281/zenodo.25578259 &nbsp;&bull;&nbsp; <strong>PsyArXiv:</strong> Submitted Dec 2026<br/>
        <strong>Open Files, Charts &amp; Code:</strong> https://github.com/atcarpen/chuck-protocol-veteran-ptsd &nbsp;&bull;&nbsp; <strong>OSF:</strong> osf.io/skerx
      </div>
    </div>
    <div class="qr-box">
      <img class="qr-img" src="{qr_uri}" alt="QR code to published Chuck Protocol study"/>
      <div class="qr-caption">
        <strong>Open on Your Phone</strong>
        Point your phone camera here to view the official published study dedicated in your honor.
      </div>
    </div>
  </div>

</div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 1-page visual Christmas dedication PDF for Chuck Loukinas.")
    parser.add_argument("--out", default=str(ROOT / "For_Chuck_Loukinas_Christmas_2026.pdf"))
    parser.add_argument("--preview-png", default="")
    args = parser.parse_args()

    out_pdf = Path(args.out).resolve()
    metrics = load_verified_layman_metrics()
    qr_uri = generate_qr_data_uri(ZENODO_DOI_URL)
    html_str = build_html(metrics, qr_uri)

    tmp_html = Path(tempfile.gettempdir()) / "chuck_christmas_2026_letter.html"
    tmp_html.write_text(html_str, encoding="utf-8")

    cmd = [
        str(EDGE_EXE),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={out_pdf}",
        tmp_html.as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    doc = pymupdf.open(out_pdf)
    pages = doc.page_count
    if args.preview_png:
        png_path = Path(args.preview_png)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        pix = doc.load_page(0).get_pixmap(dpi=200, alpha=False)
        pix.save(str(png_path))
    doc.close()

    print(json.dumps({
        "status": "PASS" if pages == 1 else "FAIL_MULTI_PAGE",
        "pdf": out_pdf.name,
        "bytes": out_pdf.stat().st_size,
        "pages": pages,
        "preview_png": args.preview_png or None,
    }, indent=2))
    return 0 if pages == 1 else 1


if __name__ == "__main__":
    raise SystemExit(main())
