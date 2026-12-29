#!/usr/bin/env python3
"""
Backfill & Programmatically Substring-Verify Zero-Trust Provenance v2 (RUN-20261222-02)
=======================================================================================
Implements the 6-tier zero-trust provenance contract (`workbench_run_schema.json` v2):
  - Passage-backed verdicts (`verified`, `contradicted`, `unsupported_leap`):
      require a programmatically substring-verified verbatim `settling_passage`
      + exact `source_locus` (with optional `search_record`).
  - Search-backed verdicts (`not_found`, `unverified_identifier`, `fabricated_citation`):
      MUST set `settling_passage = null` and require a full versioned `search_record`
      logging `source_id`, `fulltext_version`, `sections_checked`, `terms_checked`,
      and a programmatically substring-verified verbatim `closest_passage` +
      `closest_passage_locus` from the cited source itself.

Usage:
    python scripts/backfill_and_verify_settling_passages.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RUN_DIR = ROOT / "workbench_exports" / "runs" / "RUN-20261222-02"
SRC_DIR = ROOT / "local" / "scratch" / "primary_sources"
AUDIT_PATH = RUN_DIR / "audit_report.json"
LEDGER_PATH = RUN_DIR / "provenance_ledger.json"
MD_OUT_PATH = RUN_DIR / "AUDIT_VERDICTS_30_CLAIMS.md"

PASSAGE_TIERS = {"verified", "contradicted", "unsupported_leap"}
SEARCH_ONLY_TIERS = {"not_found", "unverified_identifier", "fabricated_citation"}
ALL_TIERS = [
    "verified",
    "contradicted",
    "not_found",
    "unsupported_leap",
    "unverified_identifier",
    "fabricated_citation",
]
RETRIEVAL_DATE = "2026-12-29"


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_sources() -> dict[str, dict[str, Any]]:
    abs_list = json.loads((SRC_DIR / "abstracts_all.json").read_text(encoding="utf-8"))
    abs_map = {str(a["pmid"]): a for a in abs_list}
    sources: dict[str, dict[str, Any]] = {}

    for pmid, a in abs_map.items():
        title = a.get("title") or ""
        abstract = a.get("abstract") or ""
        txt = norm_ws(f"{title} {abstract}")
        sources[f"ABS:{pmid}"] = {
            "scope": "pubmed_abstract",
            "id": f"PMID:{pmid}",
            "text": txt,
            "pmid": pmid,
            "doi": a.get("doi") or "",
            "pubdate": a.get("pubdate") or "",
        }

    for p in sorted(SRC_DIR.glob("pmc_*.json")):
        pmid = p.stem.replace("pmc_", "")
        obj = json.loads(p.read_text(encoding="utf-8"))
        ft = norm_ws(obj.get("full_text") or "")
        if ft:
            sources[f"PMC:{pmid}"] = {
                "scope": "pmc_oa_fulltext",
                "id": f"PMID:{pmid}",
                "text": ft,
                "pmid": pmid,
                "doi": (abs_map.get(pmid) or {}).get("doi") or "",
                "pubdate": (abs_map.get(pmid) or {}).get("pubdate") or "",
            }

    res_raw = (ROOT / "data" / "processed" / "results_summary.json").read_text(encoding="utf-8")
    sources["LOCAL:results_summary"] = {
        "scope": "local_artifact",
        "id": "data/processed/results_summary.json",
        "text": norm_ws(res_raw),
        "pmid": "",
        "doi": "",
        "pubdate": "",
    }
    ledger_raw = LEDGER_PATH.read_text(encoding="utf-8")
    sources["LOCAL:provenance_ledger"] = {
        "scope": "local_artifact",
        "id": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json",
        "text": norm_ws(ledger_raw),
        "pmid": "",
        "doi": "",
        "pubdate": "",
    }
    return sources


def count_terms(text: str, terms: list[str]) -> dict[str, int]:
    lower = text.lower()
    return {t: len(re.findall(re.escape(t.lower()), lower)) for t in terms}


def verify_segments(
    cid: str,
    field_name: str,
    segments: list[tuple[str, str]],
    sources: dict[str, dict[str, Any]],
) -> str:
    parts: list[str] = []
    for src_key, verbatim in segments:
        assert src_key in sources, f"{cid} ({field_name}): missing cached source {src_key}"
        src_text = sources[src_key]["text"]
        needle = norm_ws(verbatim)
        assert needle in src_text, (
            f"SUBSTRING_MISMATCH for {cid} ({field_name}) in {src_key}!\n"
            f"  NEEDLE: {needle}"
        )
        parts.append(needle)
    return " || ".join(parts)


# Full v2 zero-trust specification across all 30 claims in RUN-20261222-02:
#   17 verified | 3 contradicted | 6 not_found | 3 unsupported_leap | 1 unverified_identifier
CLAIM_SPECS: dict[str, dict[str, Any]] = {
    "CLM-01": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:24808837", "C-T animals had a significantly higher ratio than the NC-T rats [F(1, 28) = 5.57; p = 0.026]."),
            ("PMC:24808837", "Specifically, C-T animals spent 140% more time than NC-T rats in proximity to the targeted well (see Figure 3B)."),
        ],
        "source_locus": "Lambert et al. (2014), Front Behav Neurosci 8:124 | DOI 10.3389/fnbeh.2014.00124 | PMID 24808837 | PMC4009413 :: Results (Hormone Metabolites & DLM Probe Trial)",
        "urls": ["https://doi.org/10.3389/fnbeh.2014.00124", "https://pubmed.ncbi.nlm.nih.gov/24808837/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4009413/"],
        "search_spec": None,
    },
    "CLM-02": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "James et al. (2015) DOI 10.1177/0956797615583071 (PMID 26133572, PMC4526368) & Hayes, VanElzakker, & Shin (2012) DOI 10.3389/fnint.2012.00089 (PMID 23087624, PMC3466464) :: Full-text negative search",
        "urls": [
            "https://doi.org/10.1177/0956797615583071",
            "https://pubmed.ncbi.nlm.nih.gov/26133572/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC4526368/",
            "https://pubmed.ncbi.nlm.nih.gov/23087624/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC3466464/",
        ],
        "search_spec": {
            "source_key": "PMC:26133572",
            "source_id": "PMC4526368 (James et al., 2015, Psychol Sci 26(8):1201-1215)",
            "version_label": "PMC Open Access BioC JSON (VoR 2015, PMID 26133572 / PMC4526368; companion PMC3466464 also audited)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Experiment 1 & 2 Methods", "Experiment 1 & 2 Results", "General Discussion"],
            "terms": ["rumination", "absorption", "bimanual"],
            "closest_segments": [
                ("PMC:26133572", "a Tetris-only group played Tetris 24 hr after trauma-film viewing without the memory-reactivation task,"),
                ("PMC:26133572", "or between the no-task control group and the Tetris-only group, t(30.03) = 1.01, p = .32."),
                ("PMC:26133572", "reactivation-plus-Tetris group had significantly fewer intrusive memories than the Tetris-only group, t(27.96) = 2.52, p = .02, d = 0.84, as well as the reactivation-only group, t(25.68) = 3.32, p = .003, d = 1.11"),
            ],
            "closest_locus": "PMC4526368 (James et al., 2015) :: Experiment 2 Method & Results (negative boundary condition for Tetris-only without reactivation; zero test of rumination interruption or bimanual absorption)",
        },
    },
    "CLM-03": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:32852996", "Following participation in preparatory treatments, 94/391 (24%) of veterans engaged in a subsequent trauma-focused EBP (CPT or PE)."),
            ("PMC:32852996", "decreases on the PTSD Checklist for DSM-5 (PCL-5), F(1,3009) = 10.89, p = .001, and Patient Health Questionnaire-9 measure of depressive symptoms F(1,3688) = 6.74, p = .010."),
        ],
        "source_locus": "Dedert et al. (2020/2021), Psychol Serv 18(4):651-662 | DOI 10.1037/ser0000425 | PMID 32852996 | PMC8514108 :: Abstract & Results",
        "urls": ["https://doi.org/10.1037/ser0000425", "https://pubmed.ncbi.nlm.nih.gov/32852996/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8514108/"],
        "search_spec": None,
    },
    "CLM-04": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:33978989", "Among 272 veterans screening positive for ≥1 MH problem(s), 45% who received veteran peer telephone motivational coaching versus 46% of control participants initiated MH treatment (primary outcome) (hazard ratio: 1.09, 95% CI: 0.76‐1.57), representing no between‐group differences."),
        ],
        "source_locus": "Seal et al. (2021), J Rural Health 37(4):788-800 | DOI 10.1111/jrh.12582 | PMID 33978989 | PMC8519064 :: Abstract (Findings)",
        "urls": ["https://doi.org/10.1111/jrh.12582", "https://pubmed.ncbi.nlm.nih.gov/33978989/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8519064/"],
        "search_spec": None,
    },
    "CLM-05": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "Taibi, Landis, & Vitiello (2013), J Clin Sleep Med 9(3):217-225 | DOI 10.5664/jcsm.2482 | PMID 23493815 (PMC3578686 non-OA) :: Abstract negative search for claimed 63% upper bound",
        "urls": ["https://doi.org/10.5664/jcsm.2482", "https://pubmed.ncbi.nlm.nih.gov/23493815/"],
        "search_spec": {
            "source_key": "ABS:23493815",
            "source_id": "PMID:23493815 (Taibi, Landis, & Vitiello, 2013, J Clin Sleep Med 9(3):217-225)",
            "version_label": "PubMed Official Abstract XML (PMID 23493815; PMC3578686 excluded from PMC Open Access subset — publisher full text paywalled)",
            "sections_checked": ["Title", "PubMed Official Abstract (full text non-OA / paywalled)"],
            "terms": ["63%", "63", "veteran", "PTSD"],
            "closest_segments": [
                ("ABS:23493815", "Subjects were 16 community-dwelling older women (mean age 69.4 ± 8.1) with insomnia who underwent 8 nights of concurrent actigraphy and PSG."),
                ("ABS:23493815", "Epoch-by-epoch analysis showed high sensitivity (96.1%), low specificity (36.4%), and modest values on agreement (75.4%) and predictive values of sleep (74.7%) and wake (80.2%)."),
            ],
            "closest_locus": "PMID:23493815 (Taibi et al., 2013) :: PubMed Official Abstract (single point estimate wake specificity 36.4% in n=16 older women; no 63% upper bound)",
        },
    },
    "CLM-06": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "Stalder et al. (2016) DOI 10.1016/j.psyneuen.2015.10.010 (PMID 26563991) & Stalder et al. (2022) DOI 10.1016/j.psyneuen.2022.105946 (PMID 36252387) :: Abstract negative search (co-citation traced to uncited Hellhammer et al., 2007, PMID 17127010)",
        "urls": [
            "https://doi.org/10.1016/j.psyneuen.2015.10.010",
            "https://pubmed.ncbi.nlm.nih.gov/26563991/",
            "https://pubmed.ncbi.nlm.nih.gov/36252387/",
            "https://pubmed.ncbi.nlm.nih.gov/17127010/",
        ],
        "search_spec": {
            "source_key": "ABS:26563991",
            "source_id": "PMID:26563991 (Stalder et al., 2016, Psychoneuroendocrinology 63:414-432)",
            "version_label": "PubMed Official Abstract XML (PMID 26563991 & companion PMID 36252387; both publisher full texts paywalled)",
            "sections_checked": ["Title", "PubMed Official Abstract (full text paywalled; cross-checked Hellhammer et al., 2007 PMID 17127010 abstract)"],
            "terms": ["6 days", "six days", "AUCg", "AUCi"],
            "closest_segments": [
                ("ABS:26563991", "Consensus guidelines are presented on central aspects of CAR assessment, including objective control of sampling accuracy/adherence, participant instructions, covariate accounting, sampling protocols, quantification strategies as well as reporting and interpreting of CAR data."),
            ],
            "closest_locus": "PMID:26563991 (Stalder et al., 2016) :: PubMed Official Abstract (consensus guideline scope; primary 2-vs-6-day figure lives in uncited Hellhammer et al., 2007, PMID 17127010)",
        },
    },
    "CLM-07": {
        "verdict": "unverified_identifier",
        "settling_segments": None,
        "source_locus": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json :: CLM-07 (unpinned Workbench citation '[Ref 862]' with zero DOI/PMID/PMCID/author)",
        "urls": ["https://doi.org/10.1016/j.janxdis.2014.03.008", "https://pubmed.ncbi.nlm.nih.gov/24792723/", "https://pubmed.ncbi.nlm.nih.gov/25479765/"],
        "search_spec": {
            "source_key": "LOCAL:provenance_ledger",
            "source_id": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json (CLM-07 [Ref 862])",
            "version_label": "Local Workbench Run-02 provenance_ledger.json (captured 2026-12-22; checked against local run exports)",
            "sections_checked": ["provenance_ledger.json :: CLM-07", "RUN-20261222-01/cosci_run1_snapshot.md", "RUN-20261222-02/traceable_report.md"],
            "terms": ["PMC4", "10.1016/j.janxdis.2014.03.008", "24792723"],
            "closest_segments": [
                ("LOCAL:provenance_ledger", '"source_citation": "PMC DSM-5 PTSD symptom dimensions [Ref 862]", "doi_or_pmid": "Ref 862 (verify Liu et al. 2014 / Armour et al. 2015 6-factor anhedonia model)"'),
            ],
            "closest_locus": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json :: CLM-07 (verbatim unpinned citation string; underlying 6-factor anhedonia model confirmed separately in Liu et al., 2014, PMID 24792723)",
        },
    },
    "CLM-08": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "Jia et al. (2023), Transl Psychiatry 13:103 | DOI 10.1038/s41398-023-02388-4 | PMID 36977676 | PMC10050320 :: Full-text negative search for effort discounting",
        "urls": [
            "https://doi.org/10.1038/s41398-023-02388-4",
            "https://pubmed.ncbi.nlm.nih.gov/36977676/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10050320/",
        ],
        "search_spec": {
            "source_key": "PMC:36977676",
            "source_id": "PMC10050320 (Jia et al., 2023, Transl Psychiatry 13:103)",
            "version_label": "PMC Open Access BioC JSON (VoR 2023-03-28, PMID 36977676 / PMC10050320)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Materials and Methods", "Results", "Discussion", "Tables & Figures"],
            "terms": ["quadratic", "effort discounting", "effort-based", "willingness to expend"],
            "closest_segments": [
                ("PMC:36977676", "made a series of choices between sure and uncertain monetary gains and losses."),
                ("PMC:36977676", "Activity in the ventromedial prefrontal cortex (vmPFC) during valuation of uncertain options was associated with PTSD symptoms, an effect which was consistent for gains and losses, and specifically driven by numbing"),
            ],
            "closest_locus": "PMC10050320 (Jia et al., 2023) :: Abstract & Results (monetary risk/ambiguity choice fMRI task — not an effort-discounting paradigm)",
        },
    },
    "CLM-09": {
        "verdict": "unsupported_leap",
        "settling_segments": [
            ("PMC:37492451", "For both groups, significant benefits were shown during the program but rebounded by the 3-month follow-up."),
            ("PMC:36805672", "Among those who participated in a second round of intervention during the follow-up period (n = 38), 28 repeated their randomized intervention (25 surf; 3 hike) and 10 selected their non-randomized intervention (8 switched to surf; 2 switched to hike)."),
        ],
        "source_locus": "Walter et al. (2023a) valid DOI 10.3389/fpsyg.2023.1207633 (cited fpsyt 404) | PMID 37492451 | PMC10363688 :: Abstract (Results) & Walter et al. (2023b) DOI 10.1186/s12888-022-04452-7 | PMID 36805672 | PMC9936467 :: Results (active-duty MDD sample, not veteran PTSD)",
        "urls": [
            "https://doi.org/10.3389/fpsyg.2023.1207633",
            "https://pubmed.ncbi.nlm.nih.gov/37492451/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10363688/",
            "https://doi.org/10.1186/s12888-022-04452-7",
            "https://pubmed.ncbi.nlm.nih.gov/36805672/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC9936467/",
        ],
        "search_spec": {
            "source_key": "PMC:36805672",
            "source_id": "PMC9936467 (Walter et al., 2023b, BMC Psychiatry 23 — active-duty MDD RCT)",
            "version_label": "PMC Open Access BioC JSON (VoR 2023, PMID 36805672 / PMC9936467; companion PMC10363688 also audited)",
            "sections_checked": ["Title", "Abstract", "Methods", "Results", "Tables 1-4", "Discussion"],
            "terms": ["PCL-5", "10.3389/fpsyt.2023.1207633"],
            "closest_segments": [
                ("PMC:36805672", "This study compared two activity-based interventions, Surf Therapy and Hike Therapy, on depression outcomes among 96 active duty service members with MDD."),
            ],
            "closest_locus": "PMC9936467 (Walter et al., 2023b) :: Abstract (Methods — active-duty MDD primary endpoint; zero PCL-5 measurement)",
        },
    },
    "CLM-10": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:36805672", "Time × Sessions Attended −1.56 [−3.06, −0.05] .043 −0.42 [−1.72, 0.88] .518"),
            ("PMC:36805672", "Time × Sessions Attended −0.58 [−1.46, 0.30] .191 −0.13 [−0.83, 0.57] .702"),
        ],
        "source_locus": "Walter et al. (2023b), BMC Psychiatry 23 | DOI 10.1186/s12888-022-04452-7 | PMID 36805672 | PMC9936467 :: Table 2 (MADRS) & Table 3 (PHQ-9), Postprogram to 3-Month Follow-Up",
        "urls": ["https://doi.org/10.1186/s12888-022-04452-7", "https://pubmed.ncbi.nlm.nih.gov/36805672/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9936467/"],
        "search_spec": None,
    },
    "CLM-11": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:40243287", "Shaping the physical world to our ends through the left PF technical-cognition area"),
            ("PMC:40243287", "Technical reasoning refers to the ability of reasoning about the physical properties of objects and is nurtured by implicit mechanical knowledge acquired through interactions with objects."),
        ],
        "source_locus": "Osiurak et al. (2025), eLife (preprint 10.1101/2024.01.02.573935; VoR 10.7554/eLife.94578) | PMID 40243287 | PMC12005713 :: Title & Introduction",
        "urls": [
            "https://doi.org/10.7554/eLife.94578",
            "https://doi.org/10.1101/2024.01.02.573935",
            "https://pubmed.ncbi.nlm.nih.gov/40243287/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC12005713/",
        ],
        "search_spec": None,
    },
    "CLM-12": {
        "verdict": "contradicted",
        "settling_segments": [
            ("PMC:24472113", "Vibration Unexposed 5324 74.9 5158 96.9 166 3.1 0.127 Exposed 1786 25.1 1717 96.1 69 3.9 Noise Unexposed 5288 74.4 5131 97.0 157 3.0 0.005"),
            ("PMC:24472113", "Organic solvents Unexposed 6645 93.4 6437 96.9 208 3.1 0.001 Exposed 466 6.6 438 94.0 28 6.0"),
        ],
        "source_locus": "Heo et al. (2013), Ann Occup Environ Med 25:41 | DOI 10.1186/2052-4374-25-41 | PMID 24472113 | PMC3923362 :: Table 2 (vibration p=0.127 non-significant vs. organic solvents 6.0% vs. 3.1%, p=0.001 — direct reversal of claimed ranking)",
        "urls": [
            "https://doi.org/10.1186/2052-4374-25-41",
            "https://pubmed.ncbi.nlm.nih.gov/24472113/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC3923362/",
            "https://doi.org/10.1038/s41598-024-68846-1",
            "https://pubmed.ncbi.nlm.nih.gov/39103464/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC11300662/",
        ],
        "search_spec": {
            "source_key": "PMC:39103464",
            "source_id": "PMC11300662 (Tekavec et al., 2024, Sci Rep — companion cited HAVS biomarker series)",
            "version_label": "PMC Open Access BioC JSON (VoR 2024, PMID 39103464 / PMC11300662)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Methods", "Results", "Tables", "Discussion"],
            "terms": ["sleep", "insomnia"],
            "closest_segments": [
                ("PMC:39103464", "This study was of case series design and involved 92 patients diagnosed with hand-arm vibration injury."),
            ],
            "closest_locus": "PMC11300662 (Tekavec et al., 2024) :: Methods (serum biomarker case series in n=92 HAVS patients; zero sleep or insomnia outcomes)",
        },
    },
    "CLM-13": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:31971929", "7200 Automotive service technicians and mechanics 64.8 (57.4–72.3)† 7000–7630 Installation, Maintenance, and Repair 36.9 (34.6–39.3)†"),
            ("PMC:38096122", "Installation, Maintenance, and Repair (males = 46.0; females = 26.6);"),
            ("ABS:36727910", "or a diagnosis of posttraumatic stress disorder (1.24; 95% CI, 1.03 to 1.50) was more likely to contribute to IMR worker suicide compared with other occupations."),
        ],
        "source_locus": "Peterson et al. (2020) MMWR DOI 10.15585/mmwr.mm6903a1 (PMID 31971929, PMC7367035 :: Table 2); Sussell et al. (2023) MMWR DOI 10.15585/mmwr.mm7250a2 (PMID 38096122, PMC10727139 :: Results); Soupene et al. (2023) DOI 10.1097/JOM.0000000000002789 (PMID 36727910 :: Abstract)",
        "urls": [
            "https://doi.org/10.15585/mmwr.mm6903a1",
            "https://pubmed.ncbi.nlm.nih.gov/31971929/",
            "https://doi.org/10.15585/mmwr.mm7250a2",
            "https://pubmed.ncbi.nlm.nih.gov/38096122/",
            "https://doi.org/10.1097/JOM.0000000000002789",
            "https://pubmed.ncbi.nlm.nih.gov/36727910/",
        ],
        "search_spec": None,
    },
    "CLM-14": {
        "verdict": "verified",
        "settling_segments": [
            ("ABS:39761705", "The expression of Cyp17a1 is regulated by methylation, typically showing marked interspecies differences, including repression of Cyp17a1 expression in the adrenal gland of rodents."),
            ("ABS:7588219", "by the absence of 17 alpha-hydroxylase cytochrome P450 (P450c17) in adrenal glands of these rodents."),
        ],
        "source_locus": "Ohtsuki et al. (2025) Gen Comp Endocrinol DOI 10.1016/j.ygcen.2025.114661 (PMID 39761705 :: Abstract) corroborated by Keeney, Jenkins, & Waterman (1995) Endocrinology DOI 10.1210/endo.136.11.7588219 (PMID 7588219 :: Abstract)",
        "urls": [
            "https://doi.org/10.1016/j.ygcen.2025.114661",
            "https://pubmed.ncbi.nlm.nih.gov/39761705/",
            "https://doi.org/10.1210/endo.136.11.7588219",
            "https://pubmed.ncbi.nlm.nih.gov/7588219/",
        ],
        "search_spec": None,
    },
    "CLM-15": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "Cited DOI 10.1101/2024.01.02.573935 -> VoR Osiurak et al. (2025) eLife DOI 10.7554/eLife.94578 (PMID 40243287, PMC12005713) :: Wrong paper cited (delegation finding is absent from PMC12005713; lives in uncited NeuroImage DOI 10.1016/j.neuroimage.2025.121527, PMID 41106646)",
        "urls": [
            "https://doi.org/10.7554/eLife.94578",
            "https://pubmed.ncbi.nlm.nih.gov/40243287/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC12005713/",
            "https://doi.org/10.1016/j.neuroimage.2025.121527",
            "https://pubmed.ncbi.nlm.nih.gov/41106646/",
        ],
        "search_spec": {
            "source_key": "PMC:40243287",
            "source_id": "PMC12005713 (cited Osiurak et al., 2025 eLife VoR of bioRxiv 10.1101/2024.01.02.573935)",
            "version_label": "PMC Open Access BioC JSON (eLife VoR 2025, PMID 40243287 / PMC12005713)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Results", "Discussion", "Materials and Methods"],
            "terms": ["delegat", "disengag", "dlPFC", "dorsolateral"],
            "closest_segments": [
                ("PMC:40243287", "Shaping the physical world to our ends through the left PF technical-cognition area"),
                ("PMC:40243287", "Technical reasoning refers to the ability of reasoning about the physical properties of objects and is nurtured by implicit mechanical knowledge acquired through interactions with objects."),
            ],
            "closest_locus": "PMC12005713 (cited Osiurak et al., 2025 eLife) :: Title & Introduction (closest passage in the actually cited paper; zero delegation/dlPFC disengagement test — that finding lives in uncited NeuroImage PMID 41106646)",
        },
    },
    "CLM-16": {
        "verdict": "verified",
        "settling_segments": [
            ("ABS:26563991", "the validity of CAR measurement critically relies on participants closely following a timed sampling schedule, beginning with the moment of awakening."),
            ("ABS:36252387", "Disappointingly, results reveal little improvement in the implementation of central recommendations (especially objective time verification) in recent research."),
        ],
        "source_locus": "Stalder et al. (2016) DOI 10.1016/j.psyneuen.2015.10.010 (PMID 26563991 :: Abstract) & Stalder et al. (2022) DOI 10.1016/j.psyneuen.2022.105946 (PMID 36252387 :: Abstract)",
        "urls": [
            "https://doi.org/10.1016/j.psyneuen.2015.10.010",
            "https://pubmed.ncbi.nlm.nih.gov/26563991/",
            "https://doi.org/10.1016/j.psyneuen.2022.105946",
            "https://pubmed.ncbi.nlm.nih.gov/36252387/",
        ],
        "search_spec": None,
    },
    "CLM-17": {
        "verdict": "unsupported_leap",
        "settling_segments": [
            ("ABS:9862925", "SRC animals were trained for 10 days on a skilled reaching task while URC animals were trained on a simple bar pressing task. After training, microelectrode stimulation was used to derive high resolution maps of the forelimb and hindlimb representations within the motor cortex."),
            ("ABS:10873519", "We conclude that repetitive motor activity alone does not produce functional reorganization of cortical maps. Instead, we propose that motor skill acquisition, or motor learning, is a prerequisite factor in driving representational plasticity in M1."),
        ],
        "source_locus": "Kleim, Barbay, & Nudo (1998) J Neurophysiol DOI 10.1152/jn.1998.80.6.3321 (PMID 9862925 :: Abstract, adult rats) & Plautz, Milliken, & Nudo (2000) DOI 10.1006/nlme.1999.3934 (PMID 10873519 :: Abstract, adult squirrel monkeys)",
        "urls": [
            "https://doi.org/10.1152/jn.1998.80.6.3321",
            "https://pubmed.ncbi.nlm.nih.gov/9862925/",
            "https://doi.org/10.1006/nlme.1999.3934",
            "https://pubmed.ncbi.nlm.nih.gov/10873519/",
            "https://pubmed.ncbi.nlm.nih.gov/14736848/",
        ],
        "search_spec": {
            "source_key": "ABS:9862925",
            "source_id": "PMID:9862925 (Kleim, Barbay, & Nudo, 1998, J Neurophysiol 80:3321-3325)",
            "version_label": "PubMed Official Abstract XML (PMID 9862925 & companion PMID 10873519; publisher full texts paywalled)",
            "sections_checked": ["Title", "PubMed Official Abstract (animal ICMS studies; zero human/clinical sample)"],
            "terms": ["human", "veteran", "PTSD", "weekly"],
            "closest_segments": [
                ("ABS:9862925", "These results demonstrate that motor skill learning is associated with a reorganization of movement representations within the rodent motor cortex."),
            ],
            "closest_locus": "PMID:9862925 (Kleim et al., 1998) :: PubMed Official Abstract (explicitly rodent ICMS motor cortex)",
        },
    },
    "CLM-18": {
        "verdict": "unsupported_leap",
        "settling_segments": [
            ("ABS:36646816", "We trained 11 rats (5 females and 6 males) on the rodent touchscreen-based PRT and subsequently implanted them with deep electrodes in the anterior cingulate cortex (ACC) and nucleus accumbens (NAc) for local field potentials recordings during the PRT."),
            ("PMC:37338443", "Relative to vehicle, the NOP antagonist modulated electrophysiological markers of reward processing but did not affect response bias toward a more frequently rewarded stimulus."),
        ],
        "source_locus": "Iturra-Mena et al. (2023a) Neuropsychopharmacology DOI 10.1038/s41386-023-01532-4 (PMID 36646816 :: Abstract, n=11 rats) & Iturra-Mena et al. (2023b) Int J Neuropsychopharmacol DOI 10.1093/ijnp/pyad031 (PMID 37338443, PMC10388382 :: Abstract, rats — misattributed to human veteran PTSD)",
        "urls": [
            "https://doi.org/10.1038/s41386-023-01532-4",
            "https://pubmed.ncbi.nlm.nih.gov/36646816/",
            "https://doi.org/10.1093/ijnp/pyad031",
            "https://pubmed.ncbi.nlm.nih.gov/37338443/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10388382/",
        ],
        "search_spec": {
            "source_key": "PMC:37338443",
            "source_id": "PMC10388382 (Iturra-Mena et al., 2023b, Int J Neuropsychopharmacol)",
            "version_label": "PMC Open Access BioC JSON (VoR 2023, PMID 37338443 / PMC10388382; companion PMID 36646816 abstract audited)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Methods", "Results", "Discussion"],
            "terms": ["veteran", "PTSD", "posttraumatic"],
            "closest_segments": [
                ("PMC:37338443", "Relative to vehicle, the NOP antagonist modulated electrophysiological markers of reward processing but did not affect response bias toward a more frequently rewarded stimulus."),
            ],
            "closest_locus": "PMC10388382 (Iturra-Mena et al., 2023b) :: Abstract (rat pharmacology study; zero human veterans or PTSD participants)",
        },
    },
    "CLM-19": {
        "verdict": "not_found",
        "settling_segments": None,
        "source_locus": "Singh et al. (2022) Contemp Clin Trials Commun DOI 10.1016/j.conctc.2022.100884 (PMID 35036626, PMC8752164 — study protocol with zero trial outcomes) & Kessler et al. (2018) DOI 10.1037/ccp0000340 (PMID 30507232) :: Negative search for claimed -6.98 across 5 RCTs (n=359)",
        "urls": [
            "https://doi.org/10.1016/j.conctc.2022.100884",
            "https://pubmed.ncbi.nlm.nih.gov/35036626/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC8752164/",
            "https://doi.org/10.1037/ccp0000340",
            "https://pubmed.ncbi.nlm.nih.gov/30507232/",
        ],
        "search_spec": {
            "source_key": "PMC:35036626",
            "source_id": "PMC8752164 (Singh et al., 2022, Contemp Clin Trials Commun — study protocol)",
            "version_label": "PMC Open Access BioC JSON (VoR Apr 2022, PMID 35036626 / PMC8752164; companion PMID 30507232 abstract audited)",
            "sections_checked": ["Title", "Abstract", "Introduction", "Methods / Study Protocol", "Discussion"],
            "terms": ["6.98", "5 RCTs", "n=359", "veteran"],
            "closest_segments": [
                ("PMC:35036626", "A first remotely-delivered guided brief intervention to reduce intrusive memories of psychological trauma for healthcare staff working during the ongoing COVID-19 pandemic: Study protocol for a randomised controlled trial"),
                ("ABS:30507232", "This study aimed to test a novel and simple intervention, inspired by the concepts of concurrent task interference and memory reconsolidation, to reduce the occurrence of intrusive memories among inpatients with complex PTSD."),
            ],
            "closest_locus": "PMC8752164 (Singh et al., 2022) :: Title (study protocol with zero empirical results) & PMID 30507232 (Kessler et al., 2018) :: Abstract (open-label inpatient case series, not a 5-RCT meta-analysis)",
        },
    },
    "CLM-20": {
        "verdict": "verified",
        "settling_segments": [
            ("ABS:29707167", "Participants (N = 61) were recruited among Danish treatment-seeking veterans at the Department of Military Psychology in the Danish Defence."),
            ("ABS:29707167", "Anhedonia as conceptualized in depression correlated with behavioural learning (r = -0.28, p = .032). Neither anhedonia nor behavioural learning correlated with FRN. However, the anhedonia symptom cluster of PTSD did correlate with FRN (r = 0.29, p = .023). Extending upon this in an exploratory analysis, the specific PTSD-symptom emotional numbing was found to correlate moderately with FRN (r = 0.38, p = .003)."),
        ],
        "source_locus": "Eskelund, Karstoft, & Andersen (2018), Eur J Psychotraumatol 9(1):1446616 | DOI 10.1080/20008198.2018.1446616 | PMID 29707167 | PMC5912443 :: Abstract (Methods & Result)",
        "urls": ["https://doi.org/10.1080/20008198.2018.1446616", "https://pubmed.ncbi.nlm.nih.gov/29707167/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC5912443/"],
        "search_spec": None,
    },
    "CLM-21": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:34899428", "The majority of patients with PTSD, about 50–70%, suffer from recurrent distressing nightmares (see Table 1 for an overview of the most frequently occurring sleep disorders in PTSD, their characteristics, ways of assessment and treatment)."),
            ("PMC:34899428", "Moreover, sleep disturbances often persist after trauma-focused therapy. For example, Walters et al. recently showed that prolonged exposure therapy improved daytime PTSD symptoms, but did not ameliorate insomnia and nightmares in veterans with PTSD."),
        ],
        "source_locus": "Lancel et al. (2021), Front Psychiatry 12:767760 | DOI 10.3389/fpsyt.2021.767760 | PMID 34899428 | PMC8654347 :: PTSD and Sleep Disturbances",
        "urls": ["https://doi.org/10.3389/fpsyt.2021.767760", "https://pubmed.ncbi.nlm.nih.gov/34899428/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8654347/"],
        "search_spec": None,
    },
    "CLM-22": {
        "verdict": "verified",
        "settling_segments": [
            ("ABS:36845204", "In Study 1, 138 personnel also completed a memory span task and a 2-back task using colored words in which Stroop interference was introduced via the semantic content of the words. In Study 2, a separate group of 211 personnel completed measures of perceived imagery vividness and spontaneous use of visual imagery."),
            ("ABS:36845204", "However, ANCOVA and structural equation modelling revealed that PTSD-intrusions were associated with poorer working memory whereas PTSD-arousal was associated with spontaneous use of visual imagery."),
        ],
        "source_locus": "Russell & Mussap (2023), Current Psychology | DOI 10.1007/s12144-023-04338-1 | PMID 36845204 | PMC9942044 :: Abstract",
        "urls": ["https://doi.org/10.1007/s12144-023-04338-1", "https://pubmed.ncbi.nlm.nih.gov/36845204/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9942044/"],
        "search_spec": None,
    },
    "CLM-23": {
        "verdict": "contradicted",
        "settling_segments": [
            ("PMC:39899711", "As detailed in Table 1, cognitive, emotional, and physiological arousal converge on all three nodes of the cortical arousal network, but left and right anterior insula differ when it comes to other types of arousal: Sexual arousal and arousal in sleep appear in the right anterior insula, and arousal in stress disorders in the left anterior insula."),
        ],
        "source_locus": "Sabat, de Dampierre, & Tallon-Baudry (2025), PNAS 122(6):e2413808122 | DOI 10.1073/pnas.2413808122 | PMID 39899711 | PMC11831115 :: Results (Table 1 — directly contradicts 'lacks anterior insula' for sleep arousal, which appears in right anterior insula; also never tests reward/effort circuitry)",
        "urls": ["https://doi.org/10.1073/pnas.2413808122", "https://pubmed.ncbi.nlm.nih.gov/39899711/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11831115/"],
        "search_spec": {
            "source_key": "PMC:39899711",
            "source_id": "PMC11831115 (Sabat, de Dampierre, & Tallon-Baudry, 2025, PNAS 122(6):e2413808122)",
            "version_label": "PMC Open Access BioC JSON (VoR 2025-02-11, PMID 39899711 / PMC11831115)",
            "sections_checked": ["Title", "Significance", "Abstract", "Results", "Table 1", "Discussion", "Materials and Methods"],
            "terms": ["effort", "reward circuitry", "effort circuitry", "anhedonia"],
            "closest_segments": [
                ("PMC:39899711", "Sexual arousal and arousal in sleep appear in the right anterior insula, and arousal in stress disorders in the left anterior insula."),
            ],
            "closest_locus": "PMC11831115 (Sabat et al., 2025) :: Results (Table 1 discussion — arousal meta-analysis only; zero reward/effort circuitry analysis)",
        },
    },
    "CLM-24": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:35044471", "Analyses were based on all 916 randomized participants (730 [79.7%] men and 186 [20.3%] women; mean [range] age 45.2 [21–80] years),"),
            ("PMC:35044471", "Treatment dropout was higher in PE (254 participants [55.8%]) than in CPT (215 participants [46.6%]; P < .01)."),
        ],
        "source_locus": "Schnurr et al. (2022), JAMA Netw Open 5(1):e2136921 | DOI 10.1001/jamanetworkopen.2021.36921 | PMID 35044471 | PMC8771295 :: Abstract (Results)",
        "urls": ["https://doi.org/10.1001/jamanetworkopen.2021.36921", "https://pubmed.ncbi.nlm.nih.gov/35044471/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8771295/"],
        "search_spec": None,
    },
    "CLM-25": {
        "verdict": "contradicted",
        "settling_segments": [
            ("PMC:39329885", "Davis et al. conducted a study involving 209 participants, mostly veterans, who had been diagnosed with PTSD. They were randomly assigned to either a yoga program (HYP) or a walking and teaching program (WLP), attending sessions twice a week for 16 weeks."),
            ("ABS:32309986", "significantly more than the WLP at treatment end (mean difference = -5.4, effect size = 0.46, p < .001), but not at 7-month follow up (mean difference = -0.9, p = .603)."),
        ],
        "source_locus": "Cited secondary review Antos et al. (2024) Diseases 12(9):216 DOI 10.3390/diseases12090216 (PMID 39329885, PMC11431799 :: Body — directly states 'twice a week for 16 weeks', contradicting claimed 'weekly 90-minute') vs. uncited primary RCT Davis et al. (2020) DOI 10.1037/tra0000564 (PMID 32309986 :: Abstract)",
        "urls": [
            "https://doi.org/10.3390/diseases12090216",
            "https://pubmed.ncbi.nlm.nih.gov/39329885/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC11431799/",
            "https://doi.org/10.1037/tra0000564",
            "https://pubmed.ncbi.nlm.nih.gov/32309986/",
        ],
        "search_spec": {
            "source_key": "PMC:39329885",
            "source_id": "PMC11431799 (Antos et al., 2024, Diseases 12(9):216 — cited secondary review)",
            "version_label": "PMC Open Access BioC JSON (VoR Sep 2024, PMID 39329885 / PMC11431799)",
            "sections_checked": ["Title", "Abstract", "Body (Yoga / Complementary Therapies)", "Tables", "References"],
            "terms": ["90-min yoga", "weekly 90-minute", "twice a week for 16 weeks"],
            "closest_segments": [
                ("PMC:39329885", "They were randomly assigned to either a yoga program (HYP) or a walking and teaching program (WLP), attending sessions twice a week for 16 weeks."),
            ],
            "closest_locus": "PMC11431799 (Antos et al., 2024) :: Body (secondary distortion of Davis et al., 2020 schedule; sole 'weekly 90-minute' hit refers to VR-GET, not yoga)",
        },
    },
    "CLM-26": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:33978989", "Among 272 veterans screening positive for ≥1 MH problem(s), 45% who received veteran peer telephone motivational coaching versus 46% of control participants initiated MH treatment (primary outcome) (hazard ratio: 1.09, 95% CI: 0.76‐1.57), representing no between‐group differences."),
        ],
        "source_locus": "Seal et al. (2021), J Rural Health 37(4):788-800 | DOI 10.1111/jrh.12582 | PMID 33978989 | PMC8519064 :: Abstract (Findings)",
        "urls": ["https://doi.org/10.1111/jrh.12582", "https://pubmed.ncbi.nlm.nih.gov/33978989/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8519064/"],
        "search_spec": None,
    },
    "CLM-27": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:23146326", "As several authors have noted, the “crossed” design raises additional problems: contamination between treatments, and differential therapist allegiance to the treatments."),
            ("PMC:23146326", "Only one (3%) of 39 studies measured therapist treatment allegiance."),
        ],
        "source_locus": "Falkenstrom et al. (2013), J Clin Psychiatry 74(5):482-491 | DOI 10.4088/JCP.12r07848 | PMID 23146326 | PMC3683365 :: Introduction & Results",
        "urls": ["https://doi.org/10.4088/JCP.12r07848", "https://pubmed.ncbi.nlm.nih.gov/23146326/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3683365/"],
        "search_spec": None,
    },
    "CLM-28": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:30314463", "However, with few clusters (3–6), small cluster sizes (5–10), and small ICC (≤0.05) this model underestimates Type I error rates and there is no optimal model."),
            ("PMC:30314463", "provided good control of Type I error rates (model 3: mean Type I error 0.045 (SD 0.016) and model 4: mean Type I error 0.044 (SD 0.014))"),
        ],
        "source_locus": "Candlish et al. (2018), BMC Med Res Methodol 18(1):105 | DOI 10.1186/s12874-018-0559-x | PMID 30314463 | PMC6186141 :: Abstract & Results (Type I Error)",
        "urls": ["https://doi.org/10.1186/s12874-018-0559-x", "https://pubmed.ncbi.nlm.nih.gov/30314463/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC6186141/"],
        "search_spec": None,
    },
    "CLM-29": {
        "verdict": "verified",
        "settling_segments": [
            ("PMC:37546473", "Intent-to-treat linear mixed-effects models showed no significant differences between the PA and nPA conditions on change in PTSD severity."),
            ("PMC:37546473", "At post-treatment, 80.0% in the PA, and 82.7% in the nPA condition no longer met the diagnostic criteria for PTSD."),
            ("ABS:35001842", "PTSD symptom severity decreased over time (p < .0001); however, there were no significant differences between the experimental conditions."),
        ],
        "source_locus": "Voorendonk et al. (2023) Front Psychol DOI 10.3389/fpsyg.2023.1215250 (PMID 37546473, PMC10400339 :: Abstract Results) & Young-McCaughan et al. (2022) Cogn Behav Ther DOI 10.1080/16506073.2021.2001689 (PMID 35001842 :: Abstract)",
        "urls": [
            "https://doi.org/10.3389/fpsyg.2023.1215250",
            "https://pubmed.ncbi.nlm.nih.gov/37546473/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10400339/",
            "https://doi.org/10.1080/16506073.2021.2001689",
            "https://pubmed.ncbi.nlm.nih.gov/35001842/",
        ],
        "search_spec": None,
    },
    "CLM-30": {
        "verdict": "verified",
        "settling_segments": [
            ("LOCAL:results_summary", '"curr_mechanic": { "beta": -0.49339, "se": 0.21846, "t": -2.2585, "p": 0.023932, "ci_low": -0.92157, "ci_high": -0.06521 }'),
            ("LOCAL:results_summary", '"vet_x_mech": { "beta": 0.29825, "se": 0.52455, "t": 0.5686, "p": 0.569646, "ci_low": -0.72986, "ci_high": 1.32636 }'),
            ("LOCAL:results_summary", '"curr_gross_physical_labor_z": { "beta": 0.15226, "se": 0.04623, "t": 3.2938, "p": 0.000991, "ci_low": 0.06166, "ci_high": 0.24287 }'),
        ],
        "source_locus": "data/processed/results_summary.json :: nhanes_summary.model4_all_employed_adults_vet_x_mech.phq9_total_weighted (n = 12,732)",
        "urls": ["../../../data/processed/results_summary.json"],
        "search_spec": None,
    },
}


def render_markdown(audit: dict[str, Any], ledger_map: dict[str, dict[str, Any]]) -> str:
    vc = audit.get("verdict_counts") or {}
    verdicts = audit["verdicts"]
    by_tier = {t: [v for v in verdicts if v["verdict"] == t] for t in ALL_TIERS}

    all_pubmed_urls: list[str] = []
    seen_pm: set[str] = set()
    for cid in sorted(CLAIM_SPECS.keys()):
        for u in CLAIM_SPECS[cid]["urls"]:
            if "pubmed.ncbi.nlm.nih.gov/" in u and u not in seen_pm:
                seen_pm.add(u)
                all_pubmed_urls.append(u)

    lines: list[str] = [
        "# Zero-Trust Two-Stage Provenance Audit Ledger (v2) — RUN-20261222-02 (30 Claims)",
        "",
        "> **Zero-Trust Contract (v2):** A resolving HTTP-200 DOI proves a paper exists, not that it supports a claim—and forcing a pseudo-passage onto a paper that never makes the claimed point blurs contradiction with omission. Every verdict below enforces a strict epistemic split:",
        "> - **Passage-backed verdicts (`verified`, `contradicted`, `unsupported_leap`):** Paired with a programmatically substring-verified verbatim primary-source **`settling_passage`** + exact **`source_locus`**.",
        "> - **Search-backed verdicts (`not_found`, `unverified_identifier`, `fabricated_citation`):** Set **`settling_passage: null`** and instead record a reproducible **`search_record`** (`fulltext_version`, `sections_checked`, `terms_checked`, and verbatim **`closest_passage`** + locus from the cited source itself).",
        "",
        f"- **Run ID:** `{audit['run_id']}` · **Schema:** [reference/schemas/workbench_run_schema.json](../../../reference/schemas/workbench_run_schema.json) · **Machine-Readable JSON:** [audit_report.json](audit_report.json)",
        f"- **6-Tier Verdict Counts (`30` Claims Audited):** `{vc.get('verified', 0)}` **`verified`** (`56.7%`) · **`13` Quarantined / Failed** (`{vc.get('contradicted', 0)}` `contradicted`, `{vc.get('not_found', 0)}` `not_found`, `{vc.get('unsupported_leap', 0)}` `unsupported_leap`, `{vc.get('unverified_identifier', 0)}` `unverified_identifier`, `{vc.get('fabricated_citation', 0)}` `fabricated_citation`)",
        "- **Programmatic Verification:** `23 / 23` verbatim `settling_passage` substrings + `13 / 13` verbatim `search_record.closest_passage` substrings verified character-for-character via [scripts/backfill_and_verify_settling_passages.py](../../../scripts/backfill_and_verify_settling_passages.py).",
        "",
        "---",
        "",
        "## Part I — The 13 Quarantined / Failed Claims",
        "",
    ]

    def append_claim_card(v: dict[str, Any]) -> None:
        cid = v["claim_id"]
        c = ledger_map.get(cid, {})
        spec = CLAIM_SPECS[cid]
        badge = v["verdict"].upper()
        lines.append(f"#### {cid} — `{badge}` (Hypothesis `{v['hypothesis_id']}`)")
        lines.append(f"- **Co-Scientist Claim:** {c.get('claim_text', '')}")
        lines.append(f"- **Workbench Citation:** {c.get('source_citation', '')} (`{c.get('doi_or_pmid', '')}`)")
        link_str = " · ".join(f"[{u}]({u})" for u in spec["urls"])
        lines.append(f"- **Primary Source Locus:** {v['source_locus']}  ")
        lines.append(f"  **Links:** {link_str}")
        if v["settling_passage"] is not None:
            lines.append("- **Verbatim Settling Passage (Exact Primary-Source Substring):**")
            for seg in v["settling_passage"].split(" || "):
                lines.append(f"  > \"{seg}\"")
        else:
            lines.append("- **Settling Passage:** `null` *(cited source does not make this point; settled by versioned `search_record` below)*")

        sr = v.get("search_record")
        if sr:
            terms_str = ", ".join(f"`{k}` = `{cnt}`" for k, cnt in sr["terms_checked"].items())
            secs_str = ", ".join(f"`{s}`" for s in sr["sections_checked"])
            lines.append("- **Reproducible Versioned Search Record:**")
            lines.append(f"  - **Source Inspected:** `{sr['source_id']}`")
            lines.append(f"  - **Text Version:** {sr['fulltext_version']}")
            lines.append(f"  - **Sections Checked:** {secs_str}")
            lines.append(f"  - **Terms Checked (Exact Hit Counts):** {terms_str}")
            lines.append(f"  - **Closest Passage Found (`{sr['closest_passage_locus']}`):**")
            for seg in sr["closest_passage"].split(" || "):
                lines.append(f"    > \"{seg}\"")
        lines.append(f"- **Auditor Synthesis:** {v['rationale']}")
        lines.append("")

    sections_part1 = [
        ("I-A. Contradicted by Cited Primary Text (`3` Claims — Passage-Backed Refutations)", "contradicted"),
        ("I-B. Not Found in Cited Text (`6` Claims — `settling_passage: null`, Versioned Search Records)", "not_found"),
        ("I-C. Unsupported Cross-Species / Population / Design Leaps (`3` Claims — Adjacent Passage + Scope Search)", "unsupported_leap"),
        ("I-D. Unverified / Unpinned Identifier (`1` Claim — `settling_passage: null`, Search Record)", "unverified_identifier"),
    ]
    for title, tier in sections_part1:
        lines.append(f"### {title}")
        lines.append("")
        for v in by_tier[tier]:
            append_claim_card(v)

    lines.extend([
        "---",
        "",
        "## Part II — The 17 Verified Claims (Passage-Backed Entailment)",
        "",
    ])
    for v in by_tier["verified"]:
        append_claim_card(v)

    lines.extend([
        "---",
        "",
        "## Primary Bibliographic Data Attribution (PubMed / PMC Open Access)",
        "",
        "Primary abstracts and open-access full texts were retrieved via NCBI PubMed E-utilities and the PMC Open Access BioC API (`pubmed-database` wrapper). Readers reusing retrieved papers should consult the [NCBI PubMed Disclaimer](https://pubmed.ncbi.nlm.nih.gov/disclaimer/), [NCBI Policies](https://www.ncbi.nlm.nih.gov/home/about/policies/), and each article's individual publisher/Creative Commons license.",
        "",
        f"**PubMed Record URLs Verified Across This Audit (`{len(all_pubmed_urls)}` records):**",
    ])
    for u in all_pubmed_urls:
        lines.append(f"- {u}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    sources = load_sources()
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    ledger_map = {c["claim_id"]: c for c in ledger.get("claims") or []}

    verdicts = audit.get("verdicts") or []
    assert len(verdicts) == 30, f"Expected 30 verdicts, found {len(verdicts)}"

    tier_counts = {t: 0 for t in ALL_TIERS}
    settling_verified = 0
    null_settling = 0
    search_records_verified = 0
    per_claim_payload: dict[str, dict[str, Any]] = {}

    for v in verdicts:
        cid = v["claim_id"]
        assert cid in CLAIM_SPECS, f"Missing v2 spec for {cid}"
        spec = CLAIM_SPECS[cid]
        tier = spec["verdict"]
        assert tier in ALL_TIERS, f"Invalid tier {tier} for {cid}"

        # 1. Enforce passage-backed vs. search-backed epistemic purity
        if tier in PASSAGE_TIERS:
            assert spec["settling_segments"], f"{cid} ({tier}) requires settling_segments"
            settling_passage: str | None = verify_segments(cid, "settling_passage", spec["settling_segments"], sources)
            settling_verified += 1
        else:
            assert spec["settling_segments"] is None, f"{cid} ({tier}) MUST have settling_segments=None"
            assert spec["search_spec"] is not None, f"{cid} ({tier}) requires search_spec"
            settling_passage = None
            null_settling += 1

        # 2. Build & substring-verify versioned search_record when specified
        search_record = None
        if spec["search_spec"] is not None:
            ss = spec["search_spec"]
            src_obj = sources[ss["source_key"]]
            closest_passage = verify_segments(cid, "closest_passage", ss["closest_segments"], sources)
            fulltext_version = (
                f"{ss['version_label']} — {len(src_obj['text']):,} chars, retrieved {RETRIEVAL_DATE}"
            )
            search_record = {
                "source_id": ss["source_id"],
                "fulltext_version": fulltext_version,
                "sections_checked": ss["sections_checked"],
                "terms_checked": count_terms(src_obj["text"], ss["terms"]),
                "closest_passage": closest_passage,
                "closest_passage_locus": ss["closest_locus"],
            }
            search_records_verified += 1

        v["verdict"] = tier
        v["settling_passage"] = settling_passage
        v["source_locus"] = spec["source_locus"]
        v["search_record"] = search_record
        v.pop("absence_search_proof", None)

        tier_counts[tier] += 1
        per_claim_payload[cid] = {
            "verdict": tier,
            "settling_passage": settling_passage,
            "source_locus": spec["source_locus"],
            "search_record": search_record,
        }

    # Sync verdict_counts and hypothesis_summaries[*].claim_verdicts[*]
    audit["verdict_counts"] = tier_counts
    for hs in audit.get("hypothesis_summaries") or []:
        for cv in hs.get("claim_verdicts") or []:
            cid = cv.get("claim_id")
            if cid in per_claim_payload:
                cv.update(per_claim_payload[cid])
                cv.pop("absence_search_proof", None)

    AUDIT_PATH.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_text = render_markdown(audit, ledger_map)
    MD_OUT_PATH.write_text(md_text, encoding="utf-8")

    summary = {
        "status": "PASS",
        "verdict_counts": tier_counts,
        "settling_passages_verified": settling_verified,
        "null_settling_on_search_only": null_settling,
        "search_records_verified": search_records_verified,
        "total_verdicts": len(verdicts),
        "audit_json_bytes": AUDIT_PATH.stat().st_size,
        "markdown_ledger_bytes": MD_OUT_PATH.stat().st_size,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
