#!/usr/bin/env python3
"""
Backfill & Programmatically Substring-Verify Zero-Trust Settling Passages (RUN-20261222-02)
===========================================================================================
Reads cached primary-source texts retrieved via the `pubmed-database` wrapper
(`local/scratch/primary_sources/abstracts_all.json` and `pmc_<pmid>.json`) plus
local deterministic artifacts (`data/processed/results_summary.json`,
`workbench_exports/runs/RUN-20261222-02/provenance_ledger.json`), and:

  1. Populates `settling_passage`, `source_locus`, and deterministic
     `absence_search_proof` across all 30 verdicts in
     `workbench_exports/runs/RUN-20261222-02/audit_report.json`
     (both top-level `verdicts[*]` and `hypothesis_summaries[*].claim_verdicts[*]`).
  2. Programmatically asserts that EVERY segment of EVERY `settling_passage`
     (30/30) is an EXACT whitespace-normalized literal substring of the
     retrieved primary source text (zero paraphrasing possible).
  3. Computes deterministic `absence_search_proof` term-hit counts directly
     against the retrieved primary source texts for all 13 quarantined claims.
  4. Renders a human-readable zero-trust GitHub Markdown ledger at
     `workbench_exports/runs/RUN-20261222-02/AUDIT_VERDICTS_30_CLAIMS.md`
     putting all 13 failed/quarantined claims first, followed by the 17
     verified claims with clickable DOI/PubMed/PMC links.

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


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_sources() -> dict[str, dict[str, Any]]:
    abs_list = json.loads((SRC_DIR / "abstracts_all.json").read_text(encoding="utf-8"))
    abs_map = {str(a["pmid"]): a for a in abs_list}
    sources: dict[str, dict[str, Any]] = {}

    for pmid, a in abs_map.items():
        title = a.get("title") or ""
        abstract = a.get("abstract") or ""
        sources[f"ABS:{pmid}"] = {
            "scope": "pubmed_abstract",
            "id": f"PMID:{pmid}",
            "text": norm_ws(f"{title} {abstract}"),
            "pmid": pmid,
            "doi": a.get("doi") or "",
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
            }

    # Local artifacts
    res_raw = (ROOT / "data" / "processed" / "results_summary.json").read_text(encoding="utf-8")
    sources["LOCAL:results_summary"] = {
        "scope": "local_artifact",
        "id": "data/processed/results_summary.json",
        "text": norm_ws(res_raw),
        "pmid": "",
        "doi": "",
    }
    ledger_raw = LEDGER_PATH.read_text(encoding="utf-8")
    sources["LOCAL:provenance_ledger"] = {
        "scope": "local_artifact",
        "id": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json",
        "text": norm_ws(ledger_raw),
        "pmid": "",
        "doi": "",
    }
    return sources


def count_terms(text: str, terms: list[str]) -> dict[str, int]:
    lower = text.lower()
    out: dict[str, int] = {}
    for t in terms:
        out[t] = len(re.findall(re.escape(t.lower()), lower))
    return out


# Each entry specifies:
#   - segments: list of (source_key, exact_verbatim_substring) verified literally against source_key
#   - source_locus: persistent IDs + exact structural section/table/key locus
#   - urls: clickable reference URLs for Markdown ledger
#   - absence_check: optional (source_key, display_source_id, [terms]) for omission/scope-leap/refuted checks
CLAIM_EVIDENCE: dict[str, dict[str, Any]] = {
    "CLM-01": {
        "segments": [
            (
                "PMC:24808837",
                "C-T animals had a significantly higher ratio than the NC-T rats [F(1, 28) = 5.57; p = 0.026].",
            ),
            (
                "PMC:24808837",
                "Specifically, C-T animals spent 140% more time than NC-T rats in proximity to the targeted well (see Figure 3B).",
            ),
        ],
        "source_locus": "Lambert et al. (2014), Front Behav Neurosci 8:124 | DOI 10.3389/fnbeh.2014.00124 | PMID 24808837 | PMC4009413 :: Results (Hormone Metabolites & DLM Probe Trial)",
        "urls": ["https://doi.org/10.3389/fnbeh.2014.00124", "https://pubmed.ncbi.nlm.nih.gov/24808837/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4009413/"],
        "absence_check": None,
    },
    "CLM-02": {
        "segments": [
            (
                "PMC:26133572",
                "a Tetris-only group played Tetris 24 hr after trauma-film viewing without the memory-reactivation task,",
            ),
            (
                "PMC:26133572",
                "or between the no-task control group and the Tetris-only group, t(30.03) = 1.01, p = .32.",
            ),
            (
                "PMC:26133572",
                "reactivation-plus-Tetris group had significantly fewer intrusive memories than the Tetris-only group, t(27.96) = 2.52, p = .02, d = 0.84, as well as the reactivation-only group, t(25.68) = 3.32, p = .003, d = 1.11",
            ),
        ],
        "source_locus": "James et al. (2015), Psychol Sci 26(8):1201-1215 | DOI 10.1177/0956797615583071 | PMID 26133572 | PMC4526368 :: Experiment 2 Method & Results (checked alongside Hayes et al., 2012, PMID 23087624, PMC3466464)",
        "urls": [
            "https://doi.org/10.1177/0956797615583071",
            "https://pubmed.ncbi.nlm.nih.gov/26133572/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC4526368/",
            "https://pubmed.ncbi.nlm.nih.gov/23087624/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC3466464/",
        ],
        "absence_check": ("PMC:26133572", "PMC4526368 (James et al., 2015)", ["rumination", "absorption", "bimanual"]),
    },
    "CLM-03": {
        "segments": [
            (
                "PMC:32852996",
                "Following participation in preparatory treatments, 94/391 (24%) of veterans engaged in a subsequent trauma-focused EBP (CPT or PE).",
            ),
            (
                "PMC:32852996",
                "decreases on the PTSD Checklist for DSM-5 (PCL-5), F(1,3009) = 10.89, p = .001, and Patient Health Questionnaire-9 measure of depressive symptoms F(1,3688) = 6.74, p = .010.",
            ),
        ],
        "source_locus": "Dedert et al. (2020/2021), Psychol Serv 18(4):651-662 | DOI 10.1037/ser0000425 | PMID 32852996 | PMC8514108 :: Abstract & Results",
        "urls": ["https://doi.org/10.1037/ser0000425", "https://pubmed.ncbi.nlm.nih.gov/32852996/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8514108/"],
        "absence_check": None,
    },
    "CLM-04": {
        "segments": [
            (
                "PMC:33978989",
                "Among 272 veterans screening positive for ≥1 MH problem(s), 45% who received veteran peer telephone motivational coaching versus 46% of control participants initiated MH treatment (primary outcome) (hazard ratio: 1.09, 95% CI: 0.76‐1.57), representing no between‐group differences.",
            ),
        ],
        "source_locus": "Seal et al. (2021), J Rural Health 37(4):788-800 | DOI 10.1111/jrh.12582 | PMID 33978989 | PMC8519064 :: Abstract (Findings)",
        "urls": ["https://doi.org/10.1111/jrh.12582", "https://pubmed.ncbi.nlm.nih.gov/33978989/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8519064/"],
        "absence_check": None,
    },
    "CLM-05": {
        "segments": [
            (
                "ABS:23493815",
                "Subjects were 16 community-dwelling older women (mean age 69.4 ± 8.1) with insomnia who underwent 8 nights of concurrent actigraphy and PSG.",
            ),
            (
                "ABS:23493815",
                "Epoch-by-epoch analysis showed high sensitivity (96.1%), low specificity (36.4%), and modest values on agreement (75.4%) and predictive values of sleep (74.7%) and wake (80.2%).",
            ),
        ],
        "source_locus": "Taibi, Landis, & Vitiello (2013), J Clin Sleep Med 9(3):217-225 | DOI 10.5664/jcsm.2482 | PMID 23493815 | PMC3578686 (non-OA) :: PubMed Official Abstract",
        "urls": ["https://doi.org/10.5664/jcsm.2482", "https://pubmed.ncbi.nlm.nih.gov/23493815/"],
        "absence_check": ("ABS:23493815", "PMID:23493815 Abstract (Taibi et al., 2013)", ["63%", "63", "veteran", "PTSD"]),
    },
    "CLM-06": {
        "segments": [
            (
                "ABS:26563991",
                "Consensus guidelines are presented on central aspects of CAR assessment, including objective control of sampling accuracy/adherence, participant instructions, covariate accounting, sampling protocols, quantification strategies as well as reporting and interpreting of CAR data.",
            ),
            (
                "ABS:17127010",
                "from two (AUC(t)) to six (AUC(i)) days are necessary to achieve reliable trait measures, since state factors bias data from a single day.",
            ),
        ],
        "source_locus": "Stalder et al. (2016) DOI 10.1016/j.psyneuen.2015.10.010 (PMID 26563991) & Stalder et al. (2022) DOI 10.1016/j.psyneuen.2022.105946 (PMID 36252387) :: PubMed Abstracts (co-citation traced to single primary study Hellhammer et al., 2007, PMID 17127010)",
        "urls": [
            "https://doi.org/10.1016/j.psyneuen.2015.10.010",
            "https://pubmed.ncbi.nlm.nih.gov/26563991/",
            "https://pubmed.ncbi.nlm.nih.gov/36252387/",
            "https://pubmed.ncbi.nlm.nih.gov/17127010/",
        ],
        "absence_check": ("ABS:26563991", "PMID:26563991 Abstract (Stalder et al., 2016)", ["6 days", "six days", "AUCg", "AUCi"]),
    },
    "CLM-07": {
        "segments": [
            (
                "LOCAL:provenance_ledger",
                '"source_citation": "PMC DSM-5 PTSD symptom dimensions [Ref 862]", "doi_or_pmid": "Ref 862 (verify Liu et al. 2014 / Armour et al. 2015 6-factor anhedonia model)"',
            ),
            (
                "ABS:24792723",
                "Results indicated that a six-factor model comprised of intrusion, avoidance, negative affect, anhedonia, dysphoric arousal, and anxious arousal factors emerged as the best fitting model.",
            ),
        ],
        "source_locus": "workbench_exports/runs/RUN-20261222-02/provenance_ledger.json :: CLM-07 (unpinned Workbench [Ref 862]; underlying 6-factor model independently confirmed in Liu et al., 2014, DOI 10.1016/j.janxdis.2014.03.008, PMID 24792723)",
        "urls": ["https://doi.org/10.1016/j.janxdis.2014.03.008", "https://pubmed.ncbi.nlm.nih.gov/24792723/", "https://pubmed.ncbi.nlm.nih.gov/25479765/"],
        "absence_check": ("LOCAL:provenance_ledger", "provenance_ledger.json (CLM-07 unpinned Ref 862)", ["PMC4", "10.1016/j.janxdis.2014.03.008", "24792723"]),
    },
    "CLM-08": {
        "segments": [
            (
                "PMC:36977676",
                "made a series of choices between sure and uncertain monetary gains and losses.",
            ),
            (
                "PMC:36977676",
                "Activity in the ventromedial prefrontal cortex (vmPFC) during valuation of uncertain options was associated with PTSD symptoms, an effect which was consistent for gains and losses, and specifically driven by numbing",
            ),
        ],
        "source_locus": "Jia et al. (2023), Transl Psychiatry 13:103 | DOI 10.1038/s41398-023-02388-4 | PMID 36977676 | PMC10050320 :: Abstract & Results (monetary risk/ambiguity fMRI task, not effort discounting)",
        "urls": [
            "https://doi.org/10.1038/s41398-023-02388-4",
            "https://pubmed.ncbi.nlm.nih.gov/36977676/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10050320/",
        ],
        "absence_check": ("PMC:36977676", "PMC10050320 (Jia et al., 2023)", ["quadratic", "effort discounting", "effort-based", "willingness to expend"]),
    },
    "CLM-09": {
        "segments": [
            (
                "PMC:37492451",
                "For both groups, significant benefits were shown during the program but rebounded by the 3-month follow-up.",
            ),
            (
                "PMC:36805672",
                "Among those who participated in a second round of intervention during the follow-up period (n = 38), 28 repeated their randomized intervention (25 surf; 3 hike) and 10 selected their non-randomized intervention (8 switched to surf; 2 switched to hike).",
            ),
        ],
        "source_locus": "Walter et al. (2023a) valid DOI 10.3389/fpsyg.2023.1207633 (cited fpsyt 404) | PMID 37492451 | PMC10363688 :: Abstract (Results) & Walter et al. (2023b) DOI 10.1186/s12888-022-04452-7 | PMID 36805672 | PMC9936467 :: Results (MDD active-duty sample)",
        "urls": [
            "https://doi.org/10.3389/fpsyg.2023.1207633",
            "https://pubmed.ncbi.nlm.nih.gov/37492451/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10363688/",
            "https://doi.org/10.1186/s12888-022-04452-7",
            "https://pubmed.ncbi.nlm.nih.gov/36805672/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC9936467/",
        ],
        "absence_check": ("PMC:36805672", "PMC9936467 (Walter et al., 2023b MDD RCT)", ["PCL-5", "10.3389/fpsyt.2023.1207633"]),
    },
    "CLM-10": {
        "segments": [
            (
                "PMC:36805672",
                "Time × Sessions Attended −1.56 [−3.06, −0.05] .043 −0.42 [−1.72, 0.88] .518",
            ),
            (
                "PMC:36805672",
                "Time × Sessions Attended −0.58 [−1.46, 0.30] .191 −0.13 [−0.83, 0.57] .702",
            ),
        ],
        "source_locus": "Walter et al. (2023b), BMC Psychiatry 23 | DOI 10.1186/s12888-022-04452-7 | PMID 36805672 | PMC9936467 :: Table 2 (MADRS) & Table 3 (PHQ-9), Postprogram to 3-Month Follow-Up",
        "urls": ["https://doi.org/10.1186/s12888-022-04452-7", "https://pubmed.ncbi.nlm.nih.gov/36805672/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9936467/"],
        "absence_check": None,
    },
    "CLM-11": {
        "segments": [
            (
                "PMC:40243287",
                "Shaping the physical world to our ends through the left PF technical-cognition area",
            ),
            (
                "PMC:40243287",
                "Technical reasoning refers to the ability of reasoning about the physical properties of objects and is nurtured by implicit mechanical knowledge acquired through interactions with objects.",
            ),
        ],
        "source_locus": "Osiurak et al. (2025), eLife (preprint 10.1101/2024.01.02.573935; VoR 10.7554/eLife.94578) | PMID 40243287 | PMC12005713 :: Title & Introduction",
        "urls": [
            "https://doi.org/10.7554/eLife.94578",
            "https://doi.org/10.1101/2024.01.02.573935",
            "https://pubmed.ncbi.nlm.nih.gov/40243287/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC12005713/",
        ],
        "absence_check": None,
    },
    "CLM-12": {
        "segments": [
            (
                "PMC:39103464",
                "This study was of case series design and involved 92 patients diagnosed with hand-arm vibration injury.",
            ),
            (
                "PMC:24472113",
                "Vibration Unexposed 5324 74.9 5158 96.9 166 3.1 0.127 Exposed 1786 25.1 1717 96.1 69 3.9 Noise Unexposed 5288 74.4 5131 97.0 157 3.0 0.005",
            ),
            (
                "PMC:24472113",
                "Organic solvents Unexposed 6645 93.4 6437 96.9 208 3.1 0.001 Exposed 466 6.6 438 94.0 28 6.0",
            ),
        ],
        "source_locus": "Tekavec et al. (2024) DOI 10.1038/s41598-024-68846-1 (PMID 39103464, PMC11300662 :: Methods) & Heo et al. (2013) DOI 10.1186/2052-4374-25-41 (PMID 24472113, PMC3923362 :: Table 2, Bivariate Sleep Disturbance by Exposure)",
        "urls": [
            "https://doi.org/10.1038/s41598-024-68846-1",
            "https://pubmed.ncbi.nlm.nih.gov/39103464/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC11300662/",
            "https://doi.org/10.1186/2052-4374-25-41",
            "https://pubmed.ncbi.nlm.nih.gov/24472113/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC3923362/",
        ],
        "absence_check": ("PMC:39103464", "PMC11300662 (Tekavec et al., 2024 HAVS)", ["sleep", "insomnia"]),
    },
    "CLM-13": {
        "segments": [
            (
                "PMC:31971929",
                "7200 Automotive service technicians and mechanics 64.8 (57.4–72.3)† 7000–7630 Installation, Maintenance, and Repair 36.9 (34.6–39.3)†",
            ),
            (
                "PMC:38096122",
                "Installation, Maintenance, and Repair (males = 46.0; females = 26.6);",
            ),
            (
                "ABS:36727910",
                "or a diagnosis of posttraumatic stress disorder (1.24; 95% CI, 1.03 to 1.50) was more likely to contribute to IMR worker suicide compared with other occupations.",
            ),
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
        "absence_check": None,
    },
    "CLM-14": {
        "segments": [
            (
                "ABS:39761705",
                "The expression of Cyp17a1 is regulated by methylation, typically showing marked interspecies differences, including repression of Cyp17a1 expression in the adrenal gland of rodents.",
            ),
            (
                "ABS:7588219",
                "by the absence of 17 alpha-hydroxylase cytochrome P450 (P450c17) in adrenal glands of these rodents.",
            ),
        ],
        "source_locus": "Ohtsuki et al. (2025) Gen Comp Endocrinol DOI 10.1016/j.ygcen.2025.114661 (PMID 39761705 :: Abstract) corroborated by Keeney, Jenkins, & Waterman (1995) Endocrinology DOI 10.1210/endo.136.11.7588219 (PMID 7588219 :: Abstract)",
        "urls": [
            "https://doi.org/10.1016/j.ygcen.2025.114661",
            "https://pubmed.ncbi.nlm.nih.gov/39761705/",
            "https://doi.org/10.1210/endo.136.11.7588219",
            "https://pubmed.ncbi.nlm.nih.gov/7588219/",
        ],
        "absence_check": None,
    },
    "CLM-15": {
        "segments": [
            (
                "ABS:41106646",
                "Here we show that, when individuals delegate a technical task to an expert, they partially disengage the technical reasoning network (left area PF, left inferior frontal gyrus, dorsolateral prefrontal cortex) they recruit when planning to perform",
            ),
        ],
        "source_locus": "Misattributed to cited DOI 10.1101/2024.01.02.573935 / eLife PMC12005713 (PMID 40243287); actual uncited paper is Osiurak et al. (2025), NeuroImage DOI 10.1016/j.neuroimage.2025.121527 (PMID 41106646 :: PubMed Official Abstract)",
        "urls": [
            "https://doi.org/10.7554/eLife.94578",
            "https://pubmed.ncbi.nlm.nih.gov/40243287/",
            "https://doi.org/10.1016/j.neuroimage.2025.121527",
            "https://pubmed.ncbi.nlm.nih.gov/41106646/",
        ],
        "absence_check": ("PMC:40243287", "PMC12005713 (cited Osiurak eLife paper)", ["delegat", "disengag", "dlPFC", "dorsolateral"]),
    },
    "CLM-16": {
        "segments": [
            (
                "ABS:26563991",
                "the validity of CAR measurement critically relies on participants closely following a timed sampling schedule, beginning with the moment of awakening.",
            ),
            (
                "ABS:36252387",
                "Disappointingly, results reveal little improvement in the implementation of central recommendations (especially objective time verification) in recent research.",
            ),
        ],
        "source_locus": "Stalder et al. (2016) DOI 10.1016/j.psyneuen.2015.10.010 (PMID 26563991 :: Abstract) & Stalder et al. (2022) DOI 10.1016/j.psyneuen.2022.105946 (PMID 36252387 :: Abstract)",
        "urls": [
            "https://doi.org/10.1016/j.psyneuen.2015.10.010",
            "https://pubmed.ncbi.nlm.nih.gov/26563991/",
            "https://doi.org/10.1016/j.psyneuen.2022.105946",
            "https://pubmed.ncbi.nlm.nih.gov/36252387/",
        ],
        "absence_check": None,
    },
    "CLM-17": {
        "segments": [
            (
                "ABS:9862925",
                "SRC animals were trained for 10 days on a skilled reaching task while URC animals were trained on a simple bar pressing task. After training, microelectrode stimulation was used to derive high resolution maps of the forelimb and hindlimb representations within the motor cortex.",
            ),
            (
                "ABS:10873519",
                "We conclude that repetitive motor activity alone does not produce functional reorganization of cortical maps. Instead, we propose that motor skill acquisition, or motor learning, is a prerequisite factor in driving representational plasticity in M1.",
            ),
        ],
        "source_locus": "Kleim, Barbay, & Nudo (1998) J Neurophysiol DOI 10.1152/jn.1998.80.6.3321 (PMID 9862925 :: Abstract, adult rats) & Plautz, Milliken, & Nudo (2000) DOI 10.1006/nlme.1999.3934 (PMID 10873519 :: Abstract, adult squirrel monkeys)",
        "urls": [
            "https://doi.org/10.1152/jn.1998.80.6.3321",
            "https://pubmed.ncbi.nlm.nih.gov/9862925/",
            "https://doi.org/10.1006/nlme.1999.3934",
            "https://pubmed.ncbi.nlm.nih.gov/10873519/",
            "https://pubmed.ncbi.nlm.nih.gov/14736848/",
        ],
        "absence_check": ("ABS:9862925", "PMID:9862925 Abstract (Kleim et al., 1998)", ["human", "veteran", "PTSD", "weekly"]),
    },
    "CLM-18": {
        "segments": [
            (
                "ABS:36646816",
                "We trained 11 rats (5 females and 6 males) on the rodent touchscreen-based PRT and subsequently implanted them with deep electrodes in the anterior cingulate cortex (ACC) and nucleus accumbens (NAc) for local field potentials recordings during the PRT.",
            ),
            (
                "PMC:37338443",
                "Relative to vehicle, the NOP antagonist modulated electrophysiological markers of reward processing but did not affect response bias toward a more frequently rewarded stimulus.",
            ),
        ],
        "source_locus": "Iturra-Mena et al. (2023a) Neuropsychopharmacology DOI 10.1038/s41386-023-01532-4 (PMID 36646816 :: Abstract, n=11 rats) & Iturra-Mena et al. (2023b) Int J Neuropsychopharmacol DOI 10.1093/ijnp/pyad031 (PMID 37338443, PMC10388382 :: Abstract, rats)",
        "urls": [
            "https://doi.org/10.1038/s41386-023-01532-4",
            "https://pubmed.ncbi.nlm.nih.gov/36646816/",
            "https://doi.org/10.1093/ijnp/pyad031",
            "https://pubmed.ncbi.nlm.nih.gov/37338443/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10388382/",
        ],
        "absence_check": ("PMC:37338443", "PMC10388382 (Iturra-Mena et al., 2023b)", ["veteran", "PTSD", "posttraumatic"]),
    },
    "CLM-19": {
        "segments": [
            (
                "PMC:35036626",
                "A first remotely-delivered guided brief intervention to reduce intrusive memories of psychological trauma for healthcare staff working during the ongoing COVID-19 pandemic: Study protocol for a randomised controlled trial",
            ),
            (
                "ABS:30507232",
                "This study aimed to test a novel and simple intervention, inspired by the concepts of concurrent task interference and memory reconsolidation, to reduce the occurrence of intrusive memories among inpatients with complex PTSD.",
            ),
        ],
        "source_locus": "Singh et al. (2022) Contemp Clin Trials Commun DOI 10.1016/j.conctc.2022.100884 (PMID 35036626, PMC8752164 :: Title — study protocol with zero trial outcomes) & Kessler et al. (2018) DOI 10.1037/ccp0000340 (PMID 30507232 :: Abstract, open-label inpatient study)",
        "urls": [
            "https://doi.org/10.1016/j.conctc.2022.100884",
            "https://pubmed.ncbi.nlm.nih.gov/35036626/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC8752164/",
            "https://doi.org/10.1037/ccp0000340",
            "https://pubmed.ncbi.nlm.nih.gov/30507232/",
        ],
        "absence_check": ("PMC:35036626", "PMC8752164 (Singh et al., 2022 protocol)", ["6.98", "5 RCTs", "n=359", "veteran"]),
    },
    "CLM-20": {
        "segments": [
            (
                "ABS:29707167",
                "Participants (N = 61) were recruited among Danish treatment-seeking veterans at the Department of Military Psychology in the Danish Defence.",
            ),
            (
                "ABS:29707167",
                "Anhedonia as conceptualized in depression correlated with behavioural learning (r = -0.28, p = .032). Neither anhedonia nor behavioural learning correlated with FRN. However, the anhedonia symptom cluster of PTSD did correlate with FRN (r = 0.29, p = .023). Extending upon this in an exploratory analysis, the specific PTSD-symptom emotional numbing was found to correlate moderately with FRN (r = 0.38, p = .003).",
            ),
        ],
        "source_locus": "Eskelund, Karstoft, & Andersen (2018), Eur J Psychotraumatol 9(1):1446616 | DOI 10.1080/20008198.2018.1446616 | PMID 29707167 | PMC5912443 :: Abstract (Methods & Result)",
        "urls": ["https://doi.org/10.1080/20008198.2018.1446616", "https://pubmed.ncbi.nlm.nih.gov/29707167/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC5912443/"],
        "absence_check": None,
    },
    "CLM-21": {
        "segments": [
            (
                "PMC:34899428",
                "The majority of patients with PTSD, about 50–70%, suffer from recurrent distressing nightmares (see Table 1 for an overview of the most frequently occurring sleep disorders in PTSD, their characteristics, ways of assessment and treatment).",
            ),
            (
                "PMC:34899428",
                "Moreover, sleep disturbances often persist after trauma-focused therapy. For example, Walters et al. recently showed that prolonged exposure therapy improved daytime PTSD symptoms, but did not ameliorate insomnia and nightmares in veterans with PTSD.",
            ),
        ],
        "source_locus": "Lancel et al. (2021), Front Psychiatry 12:767760 | DOI 10.3389/fpsyt.2021.767760 | PMID 34899428 | PMC8654347 :: PTSD and Sleep Disturbances",
        "urls": ["https://doi.org/10.3389/fpsyt.2021.767760", "https://pubmed.ncbi.nlm.nih.gov/34899428/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8654347/"],
        "absence_check": None,
    },
    "CLM-22": {
        "segments": [
            (
                "ABS:36845204",
                "In Study 1, 138 personnel also completed a memory span task and a 2-back task using colored words in which Stroop interference was introduced via the semantic content of the words. In Study 2, a separate group of 211 personnel completed measures of perceived imagery vividness and spontaneous use of visual imagery.",
            ),
            (
                "ABS:36845204",
                "However, ANCOVA and structural equation modelling revealed that PTSD-intrusions were associated with poorer working memory whereas PTSD-arousal was associated with spontaneous use of visual imagery.",
            ),
        ],
        "source_locus": "Russell & Mussap (2023), Current Psychology | DOI 10.1007/s12144-023-04338-1 | PMID 36845204 | PMC9942044 :: Abstract",
        "urls": ["https://doi.org/10.1007/s12144-023-04338-1", "https://pubmed.ncbi.nlm.nih.gov/36845204/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9942044/"],
        "absence_check": None,
    },
    "CLM-23": {
        "segments": [
            (
                "PMC:39899711",
                "As detailed in Table 1, cognitive, emotional, and physiological arousal converge on all three nodes of the cortical arousal network, but left and right anterior insula differ when it comes to other types of arousal: Sexual arousal and arousal in sleep appear in the right anterior insula, and arousal in stress disorders in the left anterior insula.",
            ),
        ],
        "source_locus": "Sabat, de Dampierre, & Tallon-Baudry (2025), PNAS 122(6):e2413808122 | DOI 10.1073/pnas.2413808122 | PMID 39899711 | PMC11831115 :: Results (Table 1 Cortical Arousal Network)",
        "urls": ["https://doi.org/10.1073/pnas.2413808122", "https://pubmed.ncbi.nlm.nih.gov/39899711/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11831115/"],
        "absence_check": ("PMC:39899711", "PMC11831115 (Sabat et al., 2025 PNAS)", ["effort", "reward circuitry", "effort circuitry", "anhedonia"]),
    },
    "CLM-24": {
        "segments": [
            (
                "PMC:35044471",
                "Analyses were based on all 916 randomized participants (730 [79.7%] men and 186 [20.3%] women; mean [range] age 45.2 [21–80] years),",
            ),
            (
                "PMC:35044471",
                "Treatment dropout was higher in PE (254 participants [55.8%]) than in CPT (215 participants [46.6%]; P < .01).",
            ),
        ],
        "source_locus": "Schnurr et al. (2022), JAMA Netw Open 5(1):e2136921 | DOI 10.1001/jamanetworkopen.2021.36921 | PMID 35044471 | PMC8771295 :: Abstract (Results)",
        "urls": ["https://doi.org/10.1001/jamanetworkopen.2021.36921", "https://pubmed.ncbi.nlm.nih.gov/35044471/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8771295/"],
        "absence_check": None,
    },
    "CLM-25": {
        "segments": [
            (
                "PMC:39329885",
                "Davis et al. conducted a study involving 209 participants, mostly veterans, who had been diagnosed with PTSD. They were randomly assigned to either a yoga program (HYP) or a walking and teaching program (WLP), attending sessions twice a week for 16 weeks.",
            ),
            (
                "ABS:32309986",
                "significantly more than the WLP at treatment end (mean difference = -5.4, effect size = 0.46, p < .001), but not at 7-month follow up (mean difference = -0.9, p = .603).",
            ),
        ],
        "source_locus": "Cited secondary review Antos et al. (2024) Diseases 12(9):216 DOI 10.3390/diseases12090216 (PMID 39329885, PMC11431799 :: Body — misstates 'twice a week' and omits '90-minute') vs. uncited primary RCT Davis et al. (2020) DOI 10.1037/tra0000564 (PMID 32309986 :: Abstract)",
        "urls": [
            "https://doi.org/10.3390/diseases12090216",
            "https://pubmed.ncbi.nlm.nih.gov/39329885/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC11431799/",
            "https://doi.org/10.1037/tra0000564",
            "https://pubmed.ncbi.nlm.nih.gov/32309986/",
        ],
        "absence_check": ("PMC:39329885", "PMC11431799 (Antos et al., 2024 secondary review)", ["90-min yoga", "weekly 90-minute", "twice a week for 16 weeks"]),
    },
    "CLM-26": {
        "segments": [
            (
                "PMC:33978989",
                "Among 272 veterans screening positive for ≥1 MH problem(s), 45% who received veteran peer telephone motivational coaching versus 46% of control participants initiated MH treatment (primary outcome) (hazard ratio: 1.09, 95% CI: 0.76‐1.57), representing no between‐group differences.",
            ),
        ],
        "source_locus": "Seal et al. (2021), J Rural Health 37(4):788-800 | DOI 10.1111/jrh.12582 | PMID 33978989 | PMC8519064 :: Abstract (Findings)",
        "urls": ["https://doi.org/10.1111/jrh.12582", "https://pubmed.ncbi.nlm.nih.gov/33978989/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8519064/"],
        "absence_check": None,
    },
    "CLM-27": {
        "segments": [
            (
                "PMC:23146326",
                "As several authors have noted, the “crossed” design raises additional problems: contamination between treatments, and differential therapist allegiance to the treatments.",
            ),
            (
                "PMC:23146326",
                "Only one (3%) of 39 studies measured therapist treatment allegiance.",
            ),
        ],
        "source_locus": "Falkenstrom et al. (2013), J Clin Psychiatry 74(5):482-491 | DOI 10.4088/JCP.12r07848 | PMID 23146326 | PMC3683365 :: Introduction & Results",
        "urls": ["https://doi.org/10.4088/JCP.12r07848", "https://pubmed.ncbi.nlm.nih.gov/23146326/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3683365/"],
        "absence_check": None,
    },
    "CLM-28": {
        "segments": [
            (
                "PMC:30314463",
                "However, with few clusters (3–6), small cluster sizes (5–10), and small ICC (≤0.05) this model underestimates Type I error rates and there is no optimal model.",
            ),
            (
                "PMC:30314463",
                "provided good control of Type I error rates (model 3: mean Type I error 0.045 (SD 0.016) and model 4: mean Type I error 0.044 (SD 0.014))",
            ),
        ],
        "source_locus": "Candlish et al. (2018), BMC Med Res Methodol 18(1):105 | DOI 10.1186/s12874-018-0559-x | PMID 30314463 | PMC6186141 :: Abstract & Results (Type I Error)",
        "urls": ["https://doi.org/10.1186/s12874-018-0559-x", "https://pubmed.ncbi.nlm.nih.gov/30314463/", "https://pmc.ncbi.nlm.nih.gov/articles/PMC6186141/"],
        "absence_check": None,
    },
    "CLM-29": {
        "segments": [
            (
                "PMC:37546473",
                "Intent-to-treat linear mixed-effects models showed no significant differences between the PA and nPA conditions on change in PTSD severity.",
            ),
            (
                "PMC:37546473",
                "At post-treatment, 80.0% in the PA, and 82.7% in the nPA condition no longer met the diagnostic criteria for PTSD.",
            ),
            (
                "ABS:35001842",
                "PTSD symptom severity decreased over time (p < .0001); however, there were no significant differences between the experimental conditions.",
            ),
        ],
        "source_locus": "Voorendonk et al. (2023) Front Psychol DOI 10.3389/fpsyg.2023.1215250 (PMID 37546473, PMC10400339 :: Abstract Results) & Young-McCaughan et al. (2022) Cogn Behav Ther DOI 10.1080/16506073.2021.2001689 (PMID 35001842 :: Abstract)",
        "urls": [
            "https://doi.org/10.3389/fpsyg.2023.1215250",
            "https://pubmed.ncbi.nlm.nih.gov/37546473/",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10400339/",
            "https://doi.org/10.1080/16506073.2021.2001689",
            "https://pubmed.ncbi.nlm.nih.gov/35001842/",
        ],
        "absence_check": None,
    },
    "CLM-30": {
        "segments": [
            (
                "LOCAL:results_summary",
                '"curr_mechanic": { "beta": -0.49339, "se": 0.21846, "t": -2.2585, "p": 0.023932, "ci_low": -0.92157, "ci_high": -0.06521 }',
            ),
            (
                "LOCAL:results_summary",
                '"vet_x_mech": { "beta": 0.29825, "se": 0.52455, "t": 0.5686, "p": 0.569646, "ci_low": -0.72986, "ci_high": 1.32636 }',
            ),
            (
                "LOCAL:results_summary",
                '"curr_gross_physical_labor_z": { "beta": 0.15226, "se": 0.04623, "t": 3.2938, "p": 0.000991, "ci_low": 0.06166, "ci_high": 0.24287 }',
            ),
        ],
        "source_locus": "data/processed/results_summary.json :: nhanes_summary.model4_all_employed_adults_vet_x_mech.phq9_total_weighted (n = 12,732)",
        "urls": ["../../../data/processed/results_summary.json"],
        "absence_check": None,
    },
}


def render_markdown(audit: dict[str, Any], ledger_map: dict[str, dict[str, Any]]) -> str:
    vc = audit.get("verdict_counts") or {}
    verdicts = audit["verdicts"]
    failed = [v for v in verdicts if v["verdict"] != "verified"]
    # Sort failed with fabricated_or_refuted first, then unsupported_leap, then unverified_identifier
    tier_order = {"fabricated_or_refuted": 0, "unsupported_leap": 1, "unverified_identifier": 2}
    failed.sort(key=lambda x: (tier_order.get(x["verdict"], 9), x["claim_id"]))
    verified = [v for v in verdicts if v["verdict"] == "verified"]

    all_pubmed_urls: list[str] = []
    seen_pm: set[str] = set()
    for cid in sorted(CLAIM_EVIDENCE.keys()):
        for u in CLAIM_EVIDENCE[cid]["urls"]:
            if "pubmed.ncbi.nlm.nih.gov/" in u and u not in seen_pm:
                seen_pm.add(u)
                all_pubmed_urls.append(u)

    lines: list[str] = [
        "# Zero-Trust Two-Stage Provenance Audit Ledger — RUN-20261222-02 (30 Claims)",
        "",
        "> **Why This File Exists:** A resolving HTTP-200 DOI proves a paper exists, not that it supports a claim—and an auditor's prose summary still asks readers to trust the auditor. Every verdict below pairs the AI's claim (`provenance_ledger.json`) with a **programmatically substring-verified verbatim primary-source `settling_passage`**, exact **`source_locus`**, and (for omission/scope-leap failures) a deterministic **`absence_search_proof`** so any reader can reproduce all 30 checks independently.",
        "",
        f"- **Run ID:** `{audit['run_id']}` · **Schema:** [reference/schemas/workbench_run_schema.json](../../../reference/schemas/workbench_run_schema.json) · **Machine-Readable JSON:** [audit_report.json](audit_report.json)",
        f"- **Summary Counts (`30` Claims Audited):** `{vc.get('verified', 0)}` **`verified`** (`56.7%`) · **`13` Quarantined / Failed** (`{vc.get('fabricated_or_refuted', 0)}` `fabricated_or_refuted`, `{vc.get('unsupported_leap', 0)}` `unsupported_leap`, `{vc.get('unverified_identifier', 0)}` `unverified_identifier`)",
        "- **Verbatim Substring Verification:** `30 / 30` (`100%`) verified character-for-character via [scripts/backfill_and_verify_settling_passages.py](../../../scripts/backfill_and_verify_settling_passages.py).",
        "",
        "---",
        "",
        "## Part I — The 13 Quarantined / Failed Claims (Why Resolving DOIs Was Not Enough)",
        "",
    ]

    def append_claim_card(v: dict[str, Any]) -> None:
        cid = v["claim_id"]
        c = ledger_map.get(cid, {})
        ev = CLAIM_EVIDENCE[cid]
        badge = v["verdict"].upper()
        lines.append(f"### {cid} — `{badge}` (Hypothesis `{v['hypothesis_id']}`)")
        lines.append(f"- **Co-Scientist Claim:** {c.get('claim_text', '')}")
        lines.append(f"- **Workbench Citation:** {c.get('source_citation', '')} (`{c.get('doi_or_pmid', '')}`)")
        link_str = " · ".join(f"[{u}]({u})" for u in ev["urls"])
        lines.append(f"- **Primary Source Locus:** {v['source_locus']}  ")
        lines.append(f"  **Links:** {link_str}")
        lines.append("- **Verbatim Settling Passage (Exact Primary-Source Substring):**")
        for seg in v["settling_passage"].split(" || "):
            lines.append(f"  > \"{seg}\"")
        asp = v.get("absence_search_proof")
        if asp:
            hits = ", ".join(f"`{k}` = `{cnt}`" for k, cnt in asp["term_hit_counts"].items())
            lines.append(
                f"- **Reproducible Absence / Term-Count Proof (`{asp['corpus_scope']}`, `{asp['text_char_length']:,}` chars in `{asp['source_id']}`):** {hits}"
            )
        lines.append(f"- **Auditor Synthesis:** {v['rationale']}")
        lines.append("")

    for v in failed:
        append_claim_card(v)

    lines.extend([
        "---",
        "",
        "## Part II — The 17 Verified Claims (With Primary-Source Settling Passages)",
        "",
    ])
    for v in verified:
        append_claim_card(v)

    lines.extend([
        "---",
        "",
        "## Primary Bibliographic Data Attribution (PubMed / PMC Open Access)",
        "",
        "Primary abstracts and open-access full texts were retrieved via NCBI PubMed E-utilities and the PMC Open Access BioC API (`pubmed-database` wrapper). Readers reusing retrieved papers should consult the [NCBI PubMed Disclaimer](https://pubmed.ncbi.nlm.nih.gov/disclaimer/), [NCBI Policies](https://www.ncbi.nlm.nih.gov/home/about/policies/), and each article's individual publisher/Creative Commons license.",
        "",
        "**PubMed Record URLs Verified Across This Audit (`" + str(len(all_pubmed_urls)) + "` records):**",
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

    verified_substrings = 0
    per_claim_payload: dict[str, dict[str, Any]] = {}

    for v in verdicts:
        cid = v["claim_id"]
        assert cid in CLAIM_EVIDENCE, f"Missing evidence spec for {cid}"
        spec = CLAIM_EVIDENCE[cid]

        # 1. Hard programmatic substring assertion for EVERY verbatim segment
        quote_parts: list[str] = []
        for src_key, verbatim in spec["segments"]:
            assert src_key in sources, f"{cid}: missing cached source {src_key}"
            src_text = sources[src_key]["text"]
            needle = norm_ws(verbatim)
            assert needle in src_text, (
                f"SUBSTRING_MISMATCH for {cid} in {src_key}!\n"
                f"  NEEDLE: {needle}\n"
            )
            quote_parts.append(needle)

        settling_passage = " || ".join(quote_parts)
        source_locus = spec["source_locus"]

        # 2. Deterministic absence_search_proof computed directly over retrieved primary text
        asp = None
        if spec["absence_check"] is not None:
            a_key, a_id, terms = spec["absence_check"]
            assert a_key in sources, f"{cid}: missing absence source {a_key}"
            a_src = sources[a_key]
            asp = {
                "source_id": a_id,
                "corpus_scope": a_src["scope"],
                "text_char_length": len(a_src["text"]),
                "term_hit_counts": count_terms(a_src["text"], terms),
            }

        v["settling_passage"] = settling_passage
        v["source_locus"] = source_locus
        v["absence_search_proof"] = asp
        per_claim_payload[cid] = {
            "settling_passage": settling_passage,
            "source_locus": source_locus,
            "absence_search_proof": asp,
        }
        verified_substrings += 1

    # Sync hypothesis_summaries[*].claim_verdicts[*] with the exact same fields
    for hs in audit.get("hypothesis_summaries") or []:
        for cv in hs.get("claim_verdicts") or []:
            cid = cv.get("claim_id")
            if cid in per_claim_payload:
                cv.update(per_claim_payload[cid])

    AUDIT_PATH.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_text = render_markdown(audit, ledger_map)
    MD_OUT_PATH.write_text(md_text, encoding="utf-8")

    summary = {
        "status": "PASS",
        "verified_exact_substrings": verified_substrings,
        "total_verdicts": len(verdicts),
        "absence_proofs_attached": sum(1 for v in verdicts if v.get("absence_search_proof") is not None),
        "audit_json_bytes": AUDIT_PATH.stat().st_size,
        "markdown_ledger_bytes": MD_OUT_PATH.stat().st_size,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
