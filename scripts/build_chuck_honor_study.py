#!/usr/bin/env python3
"""
Chuck Honor Empirical Research Pipeline
=======================================
Reproducible empirical analysis honoring Chuck (skilled mechanic & military veteran),
exploring the connection between skilled mechanical/kinesthetic work and easing of
PTSD-related symptoms among U.S. veterans across three public federal/clinical datasets:

  1. U.S. Dept. of Labor O*NET 29.1 (Skills, Abilities, Knowledge, Work Activities)
  2. CDC NHANES 2007-2014 (4 pooled 2-year waves: E, F, G, H — public occupation codes)
  3. VA National Center for PTSD Standardized Data Repository (PTSD-Repository)
     + ClinicalTrials.gov API v2 registry scan

Pure Python + pandas + numpy + requests (zero scipy/statsmodels/matplotlib dependency).
"""

import html
import io
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"

for d in [
    RAW_DIR / "onet",
    RAW_DIR / "nhanes",
    RAW_DIR / "va_ptsd",
    RAW_DIR / "clinicaltrials",
    PROC_DIR,
    FIG_DIR,
]:
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

SOC2_TO_NHANES = {
    "11": 1, "13": 2, "15": 3, "17": 4, "19": 5,
    "21": 6, "23": 7, "25": 8, "27": 9, "29": 10,
    "31": 11, "33": 12, "35": 13, "37": 14, "39": 15,
    "41": 16, "43": 17, "45": 18, "47": 19, "49": 20,
    "51": 21, "53": 22,
}

OCC_LABELS = {
    1: "Management",
    2: "Business & Financial Operations",
    3: "Computer & Mathematical",
    4: "Architecture & Engineering",
    5: "Life, Physical, & Social Science",
    6: "Community & Social Service",
    7: "Legal",
    8: "Education, Training, & Library",
    9: "Arts, Design, Entertainment, Sports, Media",
    10: "Healthcare Practitioners & Technical",
    11: "Healthcare Support",
    12: "Protective Service",
    13: "Food Preparation & Serving",
    14: "Building & Grounds Cleaning/Maintenance",
    15: "Personal Care & Service",
    16: "Sales & Related",
    17: "Office & Administrative Support",
    18: "Farming, Fishing, & Forestry",
    19: "Construction & Extraction",
    20: "Installation, Maintenance, & Repair (Mechanics/Techs)",
    21: "Production",
    22: "Transportation & Material Moving",
    23: "Armed Forces",
}

OCC_SHORT_LABELS = {
    1: "Management",
    2: "Business/Finance",
    3: "Computer/Math",
    4: "Arch/Engineering",
    5: "Life/Phys Science",
    6: "Social Service",
    7: "Legal",
    8: "Education",
    9: "Arts/Design/Media",
    10: "Healthcare Pract.",
    11: "Healthcare Supp.",
    12: "Protective Svc",
    13: "Food Prep",
    14: "Bldg/Grounds",
    15: "Personal Care",
    16: "Sales",
    17: "Office/Admin",
    18: "Farm/Fish/Forest",
    19: "Construction",
    20: "Mechanics & Repair",
    21: "Production",
    22: "Transport/Moving",
}

BLUE_COLLAR_OTHER_CODES = {14, 18, 19, 21, 22}
PROTECTIVE_CODES = {12}


# ---------------------------------------------------------------------------
# 1A. Pure-Python Statistical Engine (Exact Student-t + OLS/WLS HC3)
# ---------------------------------------------------------------------------
def betacf(a: float, b: float, x: float) -> float:
    """Lentz continued fraction for regularized incomplete beta function."""
    maxit = 200
    eps = 3.0e-12
    fpmin = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betai(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * betacf(a, b, x) / a
    return 1.0 - bt * betacf(b, a, 1.0 - x) / b


def student_t_pvalue(t_stat: float, df: float) -> float:
    if df <= 0 or not math.isfinite(t_stat):
        return float("nan")
    x = df / (df + t_stat * t_stat)
    return max(0.0, min(1.0, betai(0.5 * df, 0.5, x)))


def self_test_stats():
    p_z = student_t_pvalue(1.95996, 100000)
    p_t10 = student_t_pvalue(2.22814, 10)
    assert abs(p_z - 0.05) < 1e-3, f"Expected ~0.05 for z=1.96, got {p_z}"
    assert abs(p_t10 - 0.05) < 1e-3, f"Expected ~0.05 for t(10)=2.228, got {p_t10}"
    print(f"[OK] Pure-Python Student-t self-test passed: p(1.96,1e5)={p_z:.5f}, p(2.228,10)={p_t10:.5f}")


def ols_hc3(y_arr, X_df: pd.DataFrame, weights=None) -> dict:
    """OLS or WLS with HC3 heteroskedasticity-robust SEs and exact Student-t p-values."""
    y = np.asarray(y_arr, dtype=float)
    X_names = ["Intercept"] + list(X_df.columns)
    X_raw = np.column_stack([np.ones(len(y)), X_df.to_numpy(dtype=float)])

    mask = np.isfinite(y) & np.all(np.isfinite(X_raw), axis=1)
    if weights is not None:
        w_in = np.asarray(weights, dtype=float)
        mask = mask & np.isfinite(w_in) & (w_in > 0)
    else:
        w_in = None

    y = y[mask]
    X = X_raw[mask]
    n, k = X.shape
    if n <= k + 2:
        return {"n": int(n), "r2": None, "terms": {}}

    if w_in is not None:
        w = w_in[mask]
        w = w / np.mean(w)
        sw = np.sqrt(w)
        Xw = X * sw[:, None]
        yw = y * sw
        y_mean_w = np.sum(w * y) / np.sum(w)
        sst = float(np.sum(w * (y - y_mean_w) ** 2))
    else:
        w = np.ones(n)
        Xw = X
        yw = y
        sst = float(np.sum((y - np.mean(y)) ** 2))

    beta = np.linalg.lstsq(Xw, yw, rcond=None)[0]
    e = yw - Xw @ beta
    sse = float(np.sum(e ** 2))
    r2 = 1.0 - (sse / sst) if sst > 0 else 0.0

    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    h = np.sum((Xw @ XtX_inv) * Xw, axis=1)
    h = np.clip(h, 0.0, 0.99)
    scale = (e ** 2) / ((1.0 - h) ** 2)
    meat = (Xw.T * scale) @ Xw
    cov = XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov), 1e-30))
    t_stats = beta / se
    df = n - k
    p_vals = [student_t_pvalue(float(t), df) for t in t_stats]

    terms = {}
    for i, name in enumerate(X_names):
        b_val = float(beta[i])
        se_val = float(se[i])
        terms[name] = {
            "beta": round(b_val, 5),
            "se": round(se_val, 5),
            "t": round(float(t_stats[i]), 4),
            "p": round(float(p_vals[i]), 6),
            "ci_low": round(b_val - 1.96 * se_val, 5),
            "ci_high": round(b_val + 1.96 * se_val, 5),
        }
    return {"n": int(n), "df": int(df), "r2": round(float(r2), 5), "terms": terms}


def weighted_mean_se(values, weights=None) -> dict:
    v = np.asarray(values, dtype=float)
    if weights is None:
        mask = np.isfinite(v)
        v = v[mask]
        n = len(v)
        if n == 0:
            return {"n": 0, "mean": None, "se": None, "ci_low": None, "ci_high": None}
        m = float(np.mean(v))
        se = float(np.std(v, ddof=1) / math.sqrt(n)) if n > 1 else 0.0
        return {
            "n": int(n),
            "mean": round(m, 4),
            "se": round(se, 4),
            "ci_low": round(m - 1.96 * se, 4),
            "ci_high": round(m + 1.96 * se, 4),
        }
    w = np.asarray(weights, dtype=float)
    mask = np.isfinite(v) & np.isfinite(w) & (w > 0)
    v = v[mask]
    w = w[mask]
    n = len(v)
    if n == 0:
        return {"n": 0, "mean": None, "se": None, "ci_low": None, "ci_high": None}
    w_sum = np.sum(w)
    m = float(np.sum(w * v) / w_sum)
    # Kish effective sample size variance estimator for weighted mean
    var_w = float(np.sum(w * (v - m) ** 2) / w_sum)
    n_eff = float((w_sum ** 2) / np.sum(w ** 2))
    se = math.sqrt(var_w / max(n_eff - 1.0, 1.0)) if n > 1 else 0.0
    return {
        "n": int(n),
        "n_eff": round(n_eff, 1),
        "mean": round(m, 4),
        "se": round(se, 4),
        "ci_low": round(m - 1.96 * se, 4),
        "ci_high": round(m + 1.96 * se, 4),
    }


def welch_t_test(x1, x2) -> dict:
    a = np.asarray(x1, dtype=float)
    b = np.asarray(x2, dtype=float)
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return {"n1": int(n1), "n2": int(n2), "diff": None, "t": None, "p": None}
    m1, m2 = float(np.mean(a)), float(np.mean(b))
    v1, v2 = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se = math.sqrt(v1 / n1 + v2 / n2)
    if se == 0:
        return {"n1": int(n1), "n2": int(n2), "diff": round(m1 - m2, 4), "t": 0.0, "p": 1.0}
    t_stat = (m1 - m2) / se
    df = ((v1 / n1 + v2 / n2) ** 2) / (
        ((v1 / n1) ** 2) / (n1 - 1) + ((v2 / n2) ** 2) / (n2 - 1)
    )
    p = student_t_pvalue(t_stat, df)
    return {
        "n1": int(n1),
        "n2": int(n2),
        "mean1": round(m1, 4),
        "mean2": round(m2, 4),
        "diff": round(m1 - m2, 4),
        "se": round(se, 4),
        "t": round(t_stat, 4),
        "df": round(df, 2),
        "p": round(p, 6),
    }


# ---------------------------------------------------------------------------
# Download Helper with Retries & Local Caching
# ---------------------------------------------------------------------------
def download_file(url: str, dest: Path, params=None, retries: int = 3) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers=HEADERS, params=params, timeout=60)
            r.raise_for_status()
            dest.write_bytes(r.content)
            return dest
        except Exception as exc:
            last_err = exc
            print(f"[WARN] Download attempt {attempt}/{retries} failed for {url}: {exc}")
            time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to download {url} after {retries} attempts: {last_err}")


def clean_sas_xpt_zeros(df: pd.DataFrame) -> pd.DataFrame:
    """Fix IBM mainframe SAS XPORT float-zero decoding artifact (~5.397605e-79 -> 0.0)."""
    for col in df.select_dtypes(include=[np.number]).columns:
        s = df[col]
        df[col] = s.where(s.abs() >= 1e-30, 0.0)
    return df


# ---------------------------------------------------------------------------
# 1B. O*NET 29.1 Mechanic Skill Signature
# ---------------------------------------------------------------------------
def run_onet_module() -> pd.DataFrame:
    print("\n--- STEP 1B: Downloading & Computing O*NET 29.1 Mechanic Skill Signature ---")
    onet_files = {
        "Skills": ("https://www.onetcenter.org/dl_files/database/db_29_1_text/Skills.txt", RAW_DIR / "onet" / "Skills.txt"),
        "Abilities": ("https://www.onetcenter.org/dl_files/database/db_29_1_text/Abilities.txt", RAW_DIR / "onet" / "Abilities.txt"),
        "Knowledge": ("https://www.onetcenter.org/dl_files/database/db_29_1_text/Knowledge.txt", RAW_DIR / "onet" / "Knowledge.txt"),
        "WorkActivities": ("https://www.onetcenter.org/dl_files/database/db_29_1_text/Work%20Activities.txt", RAW_DIR / "onet" / "Work_Activities.txt"),
    }

    target_elements = {
        "diagnostic": [
            ("Knowledge", "Mechanical"),
            ("Skills", "Repairing"),
            ("Skills", "Troubleshooting"),
            ("Skills", "Equipment Maintenance"),
            ("WorkActivities", "Repairing and Maintaining Mechanical Equipment"),
            ("WorkActivities", "Inspecting Equipment, Structures, or Materials"),
        ],
        "kinesthetic": [
            ("Abilities", "Manual Dexterity"),
            ("Abilities", "Finger Dexterity"),
            ("Abilities", "Arm-Hand Steadiness"),
            ("Abilities", "Control Precision"),
            ("Abilities", "Multilimb Coordination"),
            ("Abilities", "Visualization"),
        ],
        "gross_physical": [
            ("WorkActivities", "Performing General Physical Activities"),
            ("Abilities", "Static Strength"),
            ("Abilities", "Stamina"),
        ],
    }

    loaded = {}
    for key, (url, path) in onet_files.items():
        download_file(url, path)
        df = pd.read_csv(path, sep="\t", low_memory=False)
        df = df[df["Scale ID"] == "IM"].copy()
        if "Recommend Suppress" in df.columns:
            df = df[df["Recommend Suppress"] != "Y"]
        df["Data Value"] = pd.to_numeric(df["Data Value"], errors="coerce")
        df["soc2"] = df["O*NET-SOC Code"].astype(str).str[:2]
        df["occ_code"] = df["soc2"].map(SOC2_TO_NHANES)
        df = df[df["occ_code"].notna() & df["Data Value"].notna()].copy()
        df["occ_code"] = df["occ_code"].astype(int)
        loaded[key] = df

    occ_index = pd.DataFrame({"occ_code": list(range(1, 23))})
    occ_index["soc2"] = occ_index["occ_code"].map({v: k for k, v in SOC2_TO_NHANES.items()})
    occ_index["occupation_group"] = occ_index["occ_code"].map(OCC_LABELS)
    occ_index["short_label"] = occ_index["occ_code"].map(OCC_SHORT_LABELS)

    # Track element means & z-scores across the 22 occupation groups
    z_groups = {"diagnostic": [], "kinesthetic": [], "gross_physical": []}
    for grp_name, items in target_elements.items():
        for src_key, elem_name in items:
            sub = loaded[src_key]
            esub = sub[sub["Element Name"] == elem_name]
            assert len(esub) > 0, f"O*NET element not found: {src_key} / {elem_name}"
            means = esub.groupby("occ_code")["Data Value"].mean()
            col_raw = f"raw_{elem_name.lower().replace(' ', '_').replace('-', '_')}"
            col_z = f"z_{elem_name.lower().replace(' ', '_').replace('-', '_')}"
            occ_index[col_raw] = occ_index["occ_code"].map(means)
            mu = occ_index[col_raw].mean()
            sd = occ_index[col_raw].std(ddof=1)
            occ_index[col_z] = (occ_index[col_raw] - mu) / sd
            z_groups[grp_name].append(col_z)

    occ_index["diagnostic_troubleshooting_z"] = occ_index[z_groups["diagnostic"]].mean(axis=1)
    occ_index["kinesthetic_visuospatial_z"] = occ_index[z_groups["kinesthetic"]].mean(axis=1)
    occ_index["gross_physical_labor_z"] = occ_index[z_groups["gross_physical"]].mean(axis=1)
    occ_index["mechanic_composite_z"] = (
        occ_index["diagnostic_troubleshooting_z"] + occ_index["kinesthetic_visuospatial_z"]
    ) / 2.0
    occ_index["net_skill_over_brute_labor_z"] = (
        occ_index["mechanic_composite_z"] - occ_index["gross_physical_labor_z"]
    )

    occ_index["rank_mechanic_composite"] = occ_index["mechanic_composite_z"].rank(ascending=False).astype(int)
    occ_index["rank_diagnostic"] = occ_index["diagnostic_troubleshooting_z"].rank(ascending=False).astype(int)
    occ_index["rank_kinesthetic"] = occ_index["kinesthetic_visuospatial_z"].rank(ascending=False).astype(int)

    # Round floats neatly for CSV export
    float_cols = occ_index.select_dtypes(include=[np.number]).columns
    for c in float_cols:
        if c not in {"occ_code", "rank_mechanic_composite", "rank_diagnostic", "rank_kinesthetic"}:
            occ_index[c] = occ_index[c].round(4)

    occ_sorted = occ_index.sort_values("mechanic_composite_z", ascending=False).reset_index(drop=True)
    out_csv = PROC_DIR / "onet_22_occupations_mechanic_skill_signature.csv"
    occ_sorted.to_csv(out_csv, index=False)

    mech_row = occ_index[occ_index["occ_code"] == 20].iloc[0]
    print(
        f"[OK] O*NET 29.1 computed across 22 groups. Code 20 (Mechanics & Repair): "
        f"Composite Rank=#{mech_row['rank_mechanic_composite']} (z={mech_row['mechanic_composite_z']:.2f}), "
        f"Diagnostic Rank=#{mech_row['rank_diagnostic']} (z={mech_row['diagnostic_troubleshooting_z']:.2f}), "
        f"Kinesthetic Rank=#{mech_row['rank_kinesthetic']} (z={mech_row['kinesthetic_visuospatial_z']:.2f}), "
        f"Gross Physical z={mech_row['gross_physical_labor_z']:.2f}"
    )
    return occ_index


# ---------------------------------------------------------------------------
# 1C. CDC NHANES 2007-2014 Pooled Veteran Microdata Analysis
# ---------------------------------------------------------------------------
def run_nhanes_module(onet_df: pd.DataFrame) -> dict:
    print("\n--- STEP 1C: Downloading & Analyzing CDC NHANES 2007-2014 (4 Waves: E, F, G, H) ---")
    waves = [
        (2007, "E", "2007-2008", "DMQMILIT"),
        (2009, "F", "2009-2010", "DMQMILIT"),
        (2011, "G", "2011-2012", "DMQMILIZ"),
        (2013, "H", "2013-2014", "DMQMILIZ"),
    ]
    dpq_items = [f"DPQ0{i}0" for i in range(1, 10)]

    frames = []
    for yr, sfx, label, mil_col in waves:
        dfs = {}
        for tbl in ["DEMO", "OCQ", "DPQ"]:
            url = f"https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{yr}/DataFiles/{tbl}_{sfx}.xpt"
            path = RAW_DIR / "nhanes" / f"{tbl}_{sfx}.xpt"
            download_file(url, path)
            d = pd.read_sas(path, format="xport")
            d = clean_sas_xpt_zeros(d)
            dfs[tbl] = d

        m = dfs["DEMO"].merge(dfs["OCQ"], on="SEQN", how="left").merge(dfs["DPQ"], on="SEQN", how="left")
        m["cycle"] = label
        m["veteran"] = np.where(m[mil_col] == 1, 1.0, np.where(m[mil_col] == 2, 0.0, np.nan))
        frames.append(m)

    full = pd.concat(frames, ignore_index=True)

    # Restrict to adults >= 18 with valid veteran status
    adults = full[(full["RIDAGEYR"] >= 18) & (full["veteran"].notna())].copy()
    adults["wt8yr"] = adults["WTMEC2YR"] / 4.0

    # Clean DPQ010..DPQ100: set > 3 (7=Refused, 9=Don't know) to NaN
    for col in dpq_items + ["DPQ100"]:
        adults[col] = pd.to_numeric(adults[col], errors="coerce")
        adults.loc[adults[col] > 3, col] = np.nan
        adults.loc[adults[col] < 0, col] = np.nan

    # Sanity assertions required by plan
    for col in dpq_items + ["DPQ100"]:
        mx = adults[col].max(skipna=True)
        assert mx <= 3.0, f"Cleaning error: {col} max is {mx} > 3"

    # Compute PHQ-9 and DSM-5 PTSD overlapping symptom clusters
    valid_9 = adults[dpq_items].notna().all(axis=1)
    adults["phq9_total"] = np.where(valid_9, adults[dpq_items].sum(axis=1), np.nan)
    assert adults["phq9_total"].max(skipna=True) <= 27.0, "PHQ-9 total exceeds 27!"

    adults["mod_severe_distress"] = np.where(adults["phq9_total"].notna(), (adults["phq9_total"] >= 10).astype(float), np.nan)
    adults["anhedonia_score"] = adults["DPQ010"]
    adults["anhedonia_any"] = np.where(adults["DPQ010"].notna(), (adults["DPQ010"] >= 1).astype(float), np.nan)
    adults["crit_d_anhedonia_mood"] = np.where(
        adults["DPQ010"].notna() & adults["DPQ020"].notna(),
        adults["DPQ010"] + adults["DPQ020"],
        np.nan,
    )
    adults["crit_e_arousal_sleep_conc"] = np.where(
        adults["DPQ030"].notna() & adults["DPQ070"].notna() & adults["DPQ080"].notna(),
        adults["DPQ030"] + adults["DPQ070"] + adults["DPQ080"],
        np.nan,
    )
    adults["sleep_disturbance"] = adults["DPQ030"]
    adults["concentration_difficulty"] = adults["DPQ070"]
    adults["psychomotor_dysreg"] = adults["DPQ080"]

    # NHANES DPQ100 skip pattern: if PHQ-9 == 0 and DPQ100 is NaN, impairment is 0
    adults["dpq100_clean"] = adults["DPQ100"]
    adults.loc[(adults["phq9_total"] == 0) & (adults["dpq100_clean"].isna()), "dpq100_clean"] = 0.0
    adults["func_impairment_any"] = np.where(
        adults["dpq100_clean"].notna(), (adults["dpq100_clean"] >= 1).astype(float), np.nan
    )

    # Clean OCQ occupation & work status
    for col in ["OCD241", "OCD392"]:
        adults[col] = pd.to_numeric(adults[col], errors="coerce")
        adults.loc[(adults[col] < 1) | (adults[col] > 23), col] = np.nan

    adults["currently_working"] = adults["OCD150"].isin([1, 2]).astype(float)
    adults["curr_occ"] = np.where(adults["currently_working"] == 1, adults["OCD241"], np.nan)
    adults["career_occ"] = adults["OCD392"].combine_first(adults["OCD241"])

    # Clean demographic covariates
    adults["male"] = (adults["RIAGENDR"] == 1).astype(float)
    adults["age"] = pd.to_numeric(adults["RIDAGEYR"], errors="coerce")
    adults["pir"] = pd.to_numeric(adults["INDFMPIR"], errors="coerce")
    adults.loc[(adults["pir"] < 0) | (adults["pir"] > 5.01), "pir"] = np.nan
    adults["college_plus"] = np.where(
        adults["DMDEDUC2"].isin([4, 5]),
        1.0,
        np.where(adults["DMDEDUC2"].isin([1, 2, 3]), 0.0, np.nan),
    )

    # Merge O*NET indices onto career_occ and curr_occ
    onet_cols = [
        "occ_code",
        "diagnostic_troubleshooting_z",
        "kinesthetic_visuospatial_z",
        "gross_physical_labor_z",
        "mechanic_composite_z",
        "net_skill_over_brute_labor_z",
    ]
    onet_career = onet_df[onet_cols].rename(columns={c: f"career_{c}" for c in onet_cols if c != "occ_code"})
    onet_curr = onet_df[onet_cols].rename(columns={c: f"curr_{c}" for c in onet_cols if c != "occ_code"})

    adults = adults.merge(onet_career, left_on="career_occ", right_on="occ_code", how="left").drop(columns=["occ_code"])
    adults = adults.merge(onet_curr, left_on="curr_occ", right_on="occ_code", how="left").drop(columns=["occ_code"])

    # Veteran analytic cohort
    vets_all = adults[adults["veteran"] == 1].copy()
    vets = vets_all[vets_all["phq9_total"].notna() & vets_all["career_occ"].notna()].copy()
    vets_civilian_occ = vets[vets["career_occ"].isin(range(1, 23))].copy()
    vets_working = vets[(vets["currently_working"] == 1) & (vets["curr_occ"].isin(range(1, 23)))].copy()

    n_vets_total = len(vets_all)
    n_vets_analytic = len(vets)
    n_vet_career_mech = int((vets["career_occ"] == 20).sum())
    n_vet_active_mech = int(((vets["curr_occ"] == 20) & (vets["currently_working"] == 1)).sum())
    n_vet_former_mech = int(((vets["career_occ"] == 20) & (vets["currently_working"] == 0)).sum())

    print(
        f"[OK] NHANES 2007-2014 Adults={len(adults):,} | Total Veterans={n_vets_total:,} | "
        f"Veterans w/ complete PHQ-9 & Career Occ={n_vets_analytic:,} | "
        f"Career Veteran Mechanics (Code 20)={n_vet_career_mech} "
        f"(Active Working={n_vet_active_mech}, Former/Not Working={n_vet_former_mech})"
    )

    assert n_vets_total >= 1500, f"Too few adult veterans: {n_vets_total}"
    assert n_vet_career_mech >= 150, f"Too few career veteran mechanics: {n_vet_career_mech}"

    # Assign trade/group classification for veterans
    def classify_occ_tier(occ_val):
        if pd.isna(occ_val):
            return "Unknown"
        c = int(occ_val)
        if c == 20:
            return "Mechanics & Repair (Code 20)"
        if c in BLUE_COLLAR_OTHER_CODES:
            return "Other Blue-Collar / Manual Trades"
        if c in PROTECTIVE_CODES:
            return "Protective Service (Code 12)"
        if c == 23:
            return "Armed Forces (Career Military)"
        return "White-Collar / Service / Admin"

    vets["career_tier"] = vets["career_occ"].map(classify_occ_tier)
    vets["curr_tier"] = vets["curr_occ"].map(classify_occ_tier)
    vets["career_occ_label"] = vets["career_occ"].map(OCC_LABELS)
    vets["curr_occ_label"] = vets["curr_occ"].map(OCC_LABELS)

    # Export clean veteran analytic microdata
    export_cols = [
        "SEQN", "cycle", "age", "male", "pir", "college_plus", "wt8yr",
        "currently_working", "curr_occ", "curr_occ_label", "career_occ", "career_occ_label",
        "career_tier", "curr_tier",
        "phq9_total", "mod_severe_distress", "anhedonia_score", "anhedonia_any",
        "crit_d_anhedonia_mood", "crit_e_arousal_sleep_conc",
        "sleep_disturbance", "concentration_difficulty", "psychomotor_dysreg",
        "dpq100_clean", "func_impairment_any",
        "career_mechanic_composite_z", "career_diagnostic_troubleshooting_z",
        "career_kinesthetic_visuospatial_z", "career_gross_physical_labor_z",
        "curr_mechanic_composite_z", "curr_diagnostic_troubleshooting_z",
        "curr_kinesthetic_visuospatial_z", "curr_gross_physical_labor_z",
    ]
    vets[export_cols].to_csv(PROC_DIR / "nhanes_veterans_analytic_cohort_2007_2014.csv", index=False)

    # Occupation-level summary table across all 22 civilian groups for Veterans + Non-Veterans
    occ_summary_rows = []
    nonvets = adults[(adults["veteran"] == 0) & (adults["phq9_total"].notna()) & (adults["career_occ"].isin(range(1, 23)))].copy()
    for code in range(1, 23):
        v_car = vets[vets["career_occ"] == code]
        v_cur = vets_working[vets_working["curr_occ"] == code]
        nv_cur = nonvets[(nonvets["currently_working"] == 1) & (nonvets["curr_occ"] == code)]
        onet_row = onet_df[onet_df["occ_code"] == code].iloc[0]

        occ_summary_rows.append({
            "occ_code": code,
            "occupation_group": OCC_LABELS[code],
            "short_label": OCC_SHORT_LABELS[code],
            "mechanic_composite_z": float(onet_row["mechanic_composite_z"]),
            "diagnostic_troubleshooting_z": float(onet_row["diagnostic_troubleshooting_z"]),
            "kinesthetic_visuospatial_z": float(onet_row["kinesthetic_visuospatial_z"]),
            "gross_physical_labor_z": float(onet_row["gross_physical_labor_z"]),
            "vet_career_n": int(len(v_car)),
            "vet_career_phq9_unw": weighted_mean_se(v_car["phq9_total"])["mean"],
            "vet_career_phq9_wt": weighted_mean_se(v_car["phq9_total"], v_car["wt8yr"])["mean"],
            "vet_career_modsev_pct_wt": round(100.0 * weighted_mean_se(v_car["mod_severe_distress"], v_car["wt8yr"])["mean"], 2) if len(v_car) else None,
            "vet_active_n": int(len(v_cur)),
            "vet_active_phq9_unw": weighted_mean_se(v_cur["phq9_total"])["mean"],
            "vet_active_phq9_wt": weighted_mean_se(v_cur["phq9_total"], v_cur["wt8yr"])["mean"],
            "vet_active_crit_d_wt": weighted_mean_se(v_cur["crit_d_anhedonia_mood"], v_cur["wt8yr"])["mean"],
            "vet_active_crit_e_wt": weighted_mean_se(v_cur["crit_e_arousal_sleep_conc"], v_cur["wt8yr"])["mean"],
            "vet_active_anhedonia_pct_wt": round(100.0 * weighted_mean_se(v_cur["anhedonia_any"], v_cur["wt8yr"])["mean"], 2) if len(v_cur) else None,
            "vet_active_modsev_pct_wt": round(100.0 * weighted_mean_se(v_cur["mod_severe_distress"], v_cur["wt8yr"])["mean"], 2) if len(v_cur) else None,
            "vet_active_func_imp_pct_wt": round(100.0 * weighted_mean_se(v_cur["func_impairment_any"], v_cur["wt8yr"])["mean"], 2) if len(v_cur) else None,
            "nonvet_active_n": int(len(nv_cur)),
            "nonvet_active_phq9_wt": weighted_mean_se(nv_cur["phq9_total"], nv_cur["wt8yr"])["mean"],
        })
    occ_summary_df = pd.DataFrame(occ_summary_rows)
    occ_summary_df.to_csv(PROC_DIR / "nhanes_veterans_by_occupation_summary.csv", index=False)

    # Cohort Comparison Groups (for Figure 2 and Report Tables)
    cohort_defs = [
        ("Active Mechanics (Code 20)", vets[(vets["currently_working"] == 1) & (vets["curr_occ"] == 20)]),
        ("Active Other Blue-Collar", vets[(vets["currently_working"] == 1) & (vets["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES))]),
        ("Active Protective Service", vets[(vets["currently_working"] == 1) & (vets["curr_occ"].isin(PROTECTIVE_CODES))]),
        ("Active White-Collar/Service", vets[(vets["currently_working"] == 1) & (vets["curr_occ"].isin(range(1, 23))) & (~vets["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES | PROTECTIVE_CODES | {20}))]),
        ("Former/Non-Working Mechanics", vets[(vets["currently_working"] == 0) & (vets["career_occ"] == 20)]),
        ("Former/Non-Working Other Blue-Collar", vets[(vets["currently_working"] == 0) & (vets["career_occ"].isin(BLUE_COLLAR_OTHER_CODES))]),
        ("Former/Non-Working White-Collar/Svc", vets[(vets["currently_working"] == 0) & (vets["career_occ"].isin(range(1, 23))) & (~vets["career_occ"].isin(BLUE_COLLAR_OTHER_CODES | PROTECTIVE_CODES | {20}))]),
        ("All Career Mechanics (Active + Former)", vets[vets["career_occ"] == 20]),
        ("All Employed Veterans (Codes 1-22)", vets_working),
        ("All Non-Working Veterans (Codes 1-22)", vets[(vets["currently_working"] == 0) & (vets["career_occ"].isin(range(1, 23)))]),
    ]

    metrics_list = [
        "phq9_total", "mod_severe_distress", "crit_d_anhedonia_mood", "anhedonia_score",
        "anhedonia_any", "crit_e_arousal_sleep_conc", "sleep_disturbance",
        "dpq100_clean", "func_impairment_any", "age", "pir", "male"
    ]
    cohort_stats = {}
    for cname, df_sub in cohort_defs:
        entry = {"n": int(len(df_sub)), "unweighted": {}, "weighted": {}}
        for mcol in metrics_list:
            entry["unweighted"][mcol] = weighted_mean_se(df_sub[mcol])
            entry["weighted"][mcol] = weighted_mean_se(df_sub[mcol], df_sub["wt8yr"])
        cohort_stats[cname] = entry

    # Direct Head-to-Head Welch tests
    active_mech_df = vets[(vets["currently_working"] == 1) & (vets["curr_occ"] == 20)]
    former_mech_df = vets[(vets["currently_working"] == 0) & (vets["career_occ"] == 20)]
    active_blue_df = vets[(vets["currently_working"] == 1) & (vets["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES))]
    active_nonmech_df = vets_working[vets_working["curr_occ"] != 20]

    pairwise_tests = {}
    for outcome in ["phq9_total", "crit_d_anhedonia_mood", "anhedonia_score", "crit_e_arousal_sleep_conc", "dpq100_clean", "mod_severe_distress", "func_impairment_any"]:
        pairwise_tests[outcome] = {
            "active_mech_vs_former_mech": welch_t_test(active_mech_df[outcome], former_mech_df[outcome]),
            "active_mech_vs_active_other_blue_collar": welch_t_test(active_mech_df[outcome], active_blue_df[outcome]),
            "active_mech_vs_all_other_employed_vets": welch_t_test(active_mech_df[outcome], active_nonmech_df[outcome]),
        }

    # --- Multivariable Regressions (HC3 robust SEs, Unweighted + Survey-Weighted) ---
    # Model 1: All Veterans with career_occ in 1..22 (Active Engagement Hypothesis)
    m1_df = vets_civilian_occ.copy()
    m1_df["active_mechanic"] = ((m1_df["curr_occ"] == 20) & (m1_df["currently_working"] == 1)).astype(float)
    m1_df["former_mechanic"] = ((m1_df["career_occ"] == 20) & (m1_df["currently_working"] == 0)).astype(float)
    m1_X = m1_df[["active_mechanic", "former_mechanic", "currently_working", "age", "male", "pir", "career_gross_physical_labor_z"]]

    model1_results = {"unweighted": {}, "weighted": {}}
    for outc in ["phq9_total", "crit_d_anhedonia_mood", "crit_e_arousal_sleep_conc", "mod_severe_distress", "func_impairment_any"]:
        model1_results["unweighted"][outc] = ols_hc3(m1_df[outc], m1_X)
        model1_results["weighted"][outc] = ols_hc3(m1_df[outc], m1_X, weights=m1_df["wt8yr"])

    # Model 2: Currently Employed Veterans Only (Codes 1..22)
    m2_df = vets_working.copy()
    m2_df["curr_mechanic"] = (m2_df["curr_occ"] == 20).astype(float)

    model2_binary = {"unweighted": {}, "weighted": {}}
    model2_onet_composite = {"unweighted": {}, "weighted": {}}
    model2_onet_diag = {"unweighted": {}, "weighted": {}}

    X2_bin = m2_df[["curr_mechanic", "age", "male", "pir", "curr_gross_physical_labor_z"]]
    X2_comp = m2_df[["curr_mechanic_composite_z", "curr_gross_physical_labor_z", "age", "male", "pir"]]
    X2_diag = m2_df[["curr_diagnostic_troubleshooting_z", "curr_gross_physical_labor_z", "age", "male", "pir"]]

    for outc in ["phq9_total", "crit_d_anhedonia_mood", "anhedonia_score", "crit_e_arousal_sleep_conc", "dpq100_clean", "mod_severe_distress", "func_impairment_any"]:
        model2_binary["unweighted"][outc] = ols_hc3(m2_df[outc], X2_bin)
        model2_binary["weighted"][outc] = ols_hc3(m2_df[outc], X2_bin, weights=m2_df["wt8yr"])

        model2_onet_composite["unweighted"][outc] = ols_hc3(m2_df[outc], X2_comp)
        model2_onet_composite["weighted"][outc] = ols_hc3(m2_df[outc], X2_comp, weights=m2_df["wt8yr"])

        model2_onet_diag["unweighted"][outc] = ols_hc3(m2_df[outc], X2_diag)
        model2_onet_diag["weighted"][outc] = ols_hc3(m2_df[outc], X2_diag, weights=m2_df["wt8yr"])

    # Model 3: Head-to-Head Employed Mechanics (20) vs Employed Other Blue-Collar (14, 18, 19, 21, 22)
    m3_df = vets_working[vets_working["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES | {20})].copy()
    m3_df["curr_mechanic"] = (m3_df["curr_occ"] == 20).astype(float)
    X3 = m3_df[["curr_mechanic", "age", "male", "pir"]]
    model3_bluecollar = {"unweighted": {}, "weighted": {}}
    for outc in ["phq9_total", "crit_d_anhedonia_mood", "anhedonia_score", "crit_e_arousal_sleep_conc", "dpq100_clean", "mod_severe_distress", "func_impairment_any"]:
        model3_bluecollar["unweighted"][outc] = ols_hc3(m3_df[outc], X3)
        model3_bluecollar["weighted"][outc] = ols_hc3(m3_df[outc], X3, weights=m3_df["wt8yr"])

    # Bonus Check: Veteran x Mechanic interaction across all employed adults (Veterans + Non-Veterans)
    emp_adults = adults[(adults["currently_working"] == 1) & (adults["curr_occ"].isin(range(1, 23))) & (adults["phq9_total"].notna())].copy()
    emp_adults["curr_mechanic"] = (emp_adults["curr_occ"] == 20).astype(float)
    emp_adults["vet_x_mech"] = emp_adults["veteran"] * emp_adults["curr_mechanic"]
    X_int = emp_adults[["veteran", "curr_mechanic", "vet_x_mech", "age", "male", "pir", "curr_gross_physical_labor_z"]]
    model_interaction = {
        "phq9_total_weighted": ols_hc3(emp_adults["phq9_total"], X_int, weights=emp_adults["wt8yr"]),
        "phq9_total_unweighted": ols_hc3(emp_adults["phq9_total"], X_int),
    }

    return {
        "counts": {
            "total_adults_valid_vet_status": int(len(adults)),
            "total_veterans": int(n_vets_total),
            "veterans_complete_phq9_and_career_occ": int(n_vets_analytic),
            "veterans_civilian_career_occ_1_22": int(len(vets_civilian_occ)),
            "veterans_currently_employed_1_22": int(len(vets_working)),
            "veterans_career_mechanics_code20": int(n_vet_career_mech),
            "veterans_active_mechanics_code20": int(n_vet_active_mech),
            "veterans_former_nonworking_mechanics_code20": int(n_vet_former_mech),
            "veterans_active_other_blue_collar": int(len(active_blue_df)),
        },
        "cohort_stats": cohort_stats,
        "pairwise_tests": pairwise_tests,
        "model1_all_veterans_active_vs_former": model1_results,
        "model2_employed_veterans_binary_mechanic": model2_binary,
        "model2_employed_veterans_onet_composite": model2_onet_composite,
        "model2_employed_veterans_onet_diagnostic": model2_onet_diag,
        "model3_employed_mechanics_vs_blue_collar": model3_bluecollar,
        "model4_all_employed_adults_vet_x_mech": model_interaction,
    }


# ---------------------------------------------------------------------------
# 1D. VA PTSD-Repository + ClinicalTrials.gov API v2
# ---------------------------------------------------------------------------
def parse_pct(val):
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return np.nan
    s = str(val).strip()
    if not s:
        return np.nan
    has_pct = "%" in s
    s = s.replace("%", "").strip()
    try:
        x = float(s)
        if not has_pct and 0 < x <= 1.0:
            return x * 100.0
        if 0 <= x <= 100.0:
            return x
        return np.nan
    except ValueError:
        return np.nan


def parse_float_clean(val):
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return np.nan
    s = str(val).strip()
    # Grab leading signed float
    m = re.match(r"^[+-]?\d+(\.\d+)?", s)
    if not m:
        return np.nan
    return float(m.group(0))


def run_va_ptsd_and_trials_module() -> dict:
    print("\n--- STEP 1D: Querying VA National Center for PTSD Repository + ClinicalTrials.gov ---")
    endpoints = {
        "study_chars": ("https://ptsd-va.data.socrata.com/resource/npcj-egem.json?$limit=50000", RAW_DIR / "va_ptsd" / "study_chars_npcj_egem.json"),
        "interventions": ("https://ptsd-va.data.socrata.com/resource/jckr-i5ky.json?$limit=50000", RAW_DIR / "va_ptsd" / "interventions_jckr_i5ky.json"),
        "within_arms": ("https://ptsd-va.data.socrata.com/resource/3kei-my4p.json?$limit=50000", RAW_DIR / "va_ptsd" / "within_arms_3kei_my4p.json"),
        "dichotomous": ("https://ptsd-va.data.socrata.com/resource/xts3-vap3.json?$limit=50000", RAW_DIR / "va_ptsd" / "dichotomous_xts3_vap3.json"),
    }

    va_dfs = {}
    for key, (url, path) in endpoints.items():
        download_file(url, path)
        data = json.loads(path.read_text(encoding="utf-8"))
        va_dfs[key] = pd.DataFrame(data)
        print(f"  [VA] {key}: {len(va_dfs[key]):,} rows")

    studies = va_dfs["study_chars"]
    arms = va_dfs["interventions"].copy()
    within = va_dfs["within_arms"].copy()
    dichot = va_dfs["dichotomous"].copy()

    # Standardize join keys
    for d in [arms, within, dichot]:
        d["ptsdpubs_id_key"] = d["ptsdpubs_id"].astype(str).str.strip()
        d["arm_key"] = d["intervention_group"].astype(str).str.strip()

    arms["completion_pct"] = arms["completed_treatment_percent_2"].apply(parse_pct)
    arms["adherence_pct"] = arms["percent_adhered"].apply(parse_pct)
    arms["arm_n"] = pd.to_numeric(arms.get("arm_n_randomized"), errors="coerce")

    # Use AHRQ EPC sign-harmonized within-arm Cohen's d (epc_calculated_within_arm: negative = PTSD reduction)
    # Negate so positive values uniformly represent PTSD symptom reduction (improvement from baseline).
    within["epc_d_raw"] = within["epc_calculated_within_arm"].apply(parse_float_clean)
    within["assess_num"] = pd.to_numeric(within["assessment_point"], errors="coerce")
    within_smd = within[within["epc_d_raw"].notna()].copy()
    within_smd["es_reduction"] = -within_smd["epc_d_raw"]

    # Verify sign convention on Prolonged Exposure (PE)
    pe_check = within_smd[within_smd["ncptsd_treatment_name"].astype(str).str.contains("Prolonged Exposure", case=False, na=False)]
    pe_median = float(pe_check["es_reduction"].median()) if len(pe_check) else 0.0
    sign_note = (
        "Uses AHRQ EPC-harmonized within-arm Cohen's d (-epc_calculated_within_arm); positive values uniformly indicate PTSD symptom reduction from baseline."
    )
    print(f"  [VA] EPC-harmonized effect-size check on PE arms (n={len(pe_check)}): median reduction d=+{pe_median:.3f}")

    # Pick immediate post-treatment (assessment_point == 0, or smallest non-negative assessment_point per arm; prefer ITT)
    within_smd["is_post0"] = (within_smd["assess_num"] == 0).astype(int)
    within_smd["is_itt"] = (within_smd["analysis_type"].astype(str).str.upper() == "ITT").astype(int)
    within_smd["assess_sort"] = within_smd["assess_num"].fillna(999.0).abs()
    within_smd = within_smd.sort_values(
        ["ptsdpubs_id_key", "arm_key", "is_post0", "is_itt", "assess_sort"],
        ascending=[True, True, False, False, True],
    )
    best_pt = within_smd.groupby(["ptsdpubs_id_key", "arm_key"]).first()[["assess_sort"]].reset_index()
    best_pt = best_pt.rename(columns={"assess_sort": "best_assess"})
    within_best = within_smd.merge(best_pt, on=["ptsdpubs_id_key", "arm_key"])
    within_best = within_best[within_best["assess_sort"] == within_best["best_assess"]]
    arm_es = (
        within_best.groupby(["ptsdpubs_id_key", "arm_key"])
        .agg(within_smd_mean=("es_reduction", "mean"), within_smd_median=("es_reduction", "median"), es_n_measures=("es_reduction", "count"))
        .reset_index()
    )

    # Parse dichotomous PTSD diagnostic loss (remission / no longer meeting PTSD criteria)
    dichot["remission_pct"] = dichot["percent_achieved_diagnostic"].apply(parse_pct)
    dichot["diag_def"] = dichot["diagnostic_change_definition_1"].astype(str).str.lower()
    dichot["assess_num"] = pd.to_numeric(dichot["assessment_point"], errors="coerce")
    dichot_loss = dichot[
        dichot["remission_pct"].notna()
        & dichot["diag_def"].str.contains("loss|no longer|not meeting|remission|without ptsd|negative", regex=True)
    ].copy()
    dichot_loss["assess_sort"] = dichot_loss["assess_num"].fillna(999.0).abs()
    dichot_loss = dichot_loss.sort_values(["ptsdpubs_id_key", "arm_key", "assess_sort"])
    arm_remiss = (
        dichot_loss.groupby(["ptsdpubs_id_key", "arm_key"])
        .first()[["remission_pct"]]
        .reset_index()
    )

    arms = arms.merge(arm_es, on=["ptsdpubs_id_key", "arm_key"], how="left")
    arms = arms.merge(arm_remiss, on=["ptsdpubs_id_key", "arm_key"], how="left")

    # Audit for Skilled Mechanical / Automotive / Woodworking / Vocational-Craft RCT arms
    mech_craft_pattern = re.compile(
        r"\b(mechanic|mechanical|automotive|vehicle|engine|motorcycl|woodwork|carpentr|metalwork|"
        r"welding|makerspace|men's shed|pottery|ceramics|fly[- ]?tying|fly[- ]?fishing|handcraft|"
        r"craft therapy|vocational rehabilitation|occupational craft)\b",
        re.IGNORECASE,
    )
    raw_mech_hits = []
    for idx, row in arms.iterrows():
        text = " | ".join([
            str(row.get("ncptsd_treatment_name", "") or ""),
            str(row.get("treatment_name", "") or ""),
            str(row.get("treatment_desc", "") or ""),
        ])
        m = mech_craft_pattern.search(text)
        if m:
            raw_mech_hits.append({
                "study_id": row.get("study_id"),
                "author_year": row.get("author_year"),
                "ncptsd_treatment_name": row.get("ncptsd_treatment_name"),
                "treatment_name": row.get("treatment_name"),
                "matched_term": m.group(0),
                "desc_snippet": str(row.get("treatment_desc", ""))[:220],
            })
    print(f"  [VA] Raw mechanical/craft regex hits across {len(arms)} RCT arms: {len(raw_mech_hits)}")
    for h in raw_mech_hits[:10]:
        print("     HIT:", h["author_year"], "|", h["matched_term"], "|", h["treatment_name"], "|", h["desc_snippet"][:100])

    # Classify every arm cleanly into mutually exclusive Modality Tiers
    def classify_arm(row) -> str:
        ncp = str(row.get("ncptsd_treatment_name") or "").lower()
        tname = str(row.get("treatment_name") or "").lower()
        tdesc = str(row.get("treatment_desc") or "").lower()
        sclass = str(row.get("study_class") or "").lower()
        ctrl = str(row.get("control") or "").lower()
        pharm = str(row.get("pharmacotherapy") or "").lower()
        bio = str(row.get("nonpharm_biologic") or "").lower()
        combo_txt = f"{ncp} {tname}"
        full_txt = f"{ncp} {tname} {tdesc}"

        # Exclude false positives when checking for true mechanical/craft interventions
        is_mech_craft = bool(
            re.search(
                r"\b(automotive|woodwork|carpentr|metalwork|welding|makerspace|men's shed|pottery|ceramics|fly[- ]?tying|fly[- ]?fishing|handcraft|craft therapy|motorcycle|engine repair|vehicle repair|mechanic training)\b",
                full_txt,
            )
        )
        if is_mech_craft:
            return "Skilled Mechanical / Craft / Trade"

        # Controls first
        if ctrl == "yes" or any(
            k in ncp for k in ["waitlist", "placebo", "sham", "treatment as usual", "minimal attention", "no treatment", "assessment only"]
        ):
            return "Control / Waitlist / Placebo / TAU"

        # Active Embodied / Physical / Behavioral-Skill Modalities
        if any(
            k in combo_txt
            for k in [
                "exercise", "yoga", "tai chi", "qigong", "animal-assisted", "equine", "service dog",
                "horse", "sailing", "surf", "adventure", "outdoor", "recreation", "horticultur",
                "garden", "music", "art therapy", "dance", "behavioral activation", "physical activity",
                "aerobic", "walking", "running", "resistance training", "sport", "acupuncture",
                "massage", "martial art", "nature", "camping", "hiking", "vocational"
            ]
        ):
            return "Active Embodied / Physical / Skill-Based"

        # Visuospatial / Somatic / Sensorimotor Dual-Task Modalities
        if any(
            k in combo_txt
            for k in [
                "emdr", "eye movement", "somatic", "biofeedback", "neurofeedback",
                "virtual reality", "tetris", "visuospatial", "sensorimotor", "reconsolidation",
                "accelerated resolution", "brainspotting", "emotional freedom", "tapping", "thought field"
            ]
        ):
            return "Visuospatial / Somatic / Dual-Task"

        # Standard Verbal Trauma-Focused Psychotherapy
        if any(
            k in combo_txt
            for k in [
                "prolonged exposure", "cognitive processing therapy", "tf-cbt",
                "trauma-focused", "narrative exposure", "written", "exposure therapy",
                "cognitive therapy", "imagery rehearsal", "imaginal exposure", "brief eclectic",
                "dialogical exposure", "metacognitive", "rescripting"
            ]
        ):
            return "Verbal Trauma-Focused Psychotherapy"

        # Pharmacotherapy & Biologic (TMS, ketamine, SSRI, VNS, etc.)
        if pharm == "yes" or bio == "yes" or "pharmacotherapy" in sclass or "biologic" in sclass:
            return "Pharmacotherapy & Biologic"

        # Non-Trauma Verbal / Mindfulness / Supportive
        if any(
            k in combo_txt
            for k in [
                "present-centered", "supportive", "mindfulness", "mbsr", "meditation",
                "mantram", "psychoeducation", "coping", "stress inoculation", "relaxation",
                "self-help", "interpersonal", "psychodynamic", "acceptance and commitment",
                "act", "cbt", "counseling", "hypnotherapy", "seeking safety", "group therapy",
                "dialectical", "skills training", "stair", "sleep", "insomnia", "anger", "breathing"
            ]
        ):
            return "Non-Trauma Verbal / Mindfulness / Supportive"

        return "Other Non-Pharmacologic"

    arms["modality_tier"] = arms.apply(classify_arm, axis=1)
    arms["is_military_veteran"] = arms["military_status"].astype(str).str.contains(
        "veteran|military|mixed", case=False, na=False
    )
    arms["is_pure_military_veteran"] = arms["military_status"].astype(str).str.lower().isin(
        ["veteran", "military", "veteran and active duty", "active duty"]
    )

    # Save arm-level classified table
    arm_export_cols = [
        "study_id", "ptsdpubs_id", "author_year", "study_publication_year",
        "military_status", "is_military_veteran", "study_class", "modality_tier",
        "ncptsd_treatment_name", "treatment_name", "cih", "psychotherapy", "pharmacotherapy",
        "arm_n", "completion_pct", "adherence_pct", "within_smd_mean", "within_smd_median", "remission_pct",
    ]
    existing_export = [c for c in arm_export_cols if c in arms.columns]
    arms[existing_export].to_csv(PROC_DIR / "va_ptsd_repository_arms_classified.csv", index=False)

    # Summarize by modality tier for ALL studies and for MILITARY/VETERAN studies
    tier_order = [
        "Skilled Mechanical / Craft / Trade",
        "Active Embodied / Physical / Skill-Based",
        "Visuospatial / Somatic / Dual-Task",
        "Verbal Trauma-Focused Psychotherapy",
        "Non-Trauma Verbal / Mindfulness / Supportive",
        "Pharmacotherapy & Biologic",
        "Control / Waitlist / Placebo / TAU",
        "Other Non-Pharmacologic",
    ]

    summary_rows = []
    for scope_name, sub_df in [
        ("All RCTs", arms),
        ("Military/Veteran (incl. Mixed)", arms[arms["is_military_veteran"]]),
        ("Veteran/Military Only", arms[arms["is_pure_military_veteran"]]),
    ]:
        for tier in tier_order:
            tdf = sub_df[sub_df["modality_tier"] == tier]
            comp = tdf["completion_pct"].dropna()
            es = tdf["within_smd_mean"].dropna()
            rem = tdf["remission_pct"].dropna()
            summary_rows.append({
                "scope": scope_name,
                "modality_tier": tier,
                "n_arms": int(len(tdf)),
                "pct_of_scope_arms": round(100.0 * len(tdf) / max(len(sub_df), 1), 2),
                "total_randomized_n": int(tdf["arm_n"].sum(skipna=True)),
                "completion_n_arms": int(len(comp)),
                "completion_mean_pct": round(float(comp.mean()), 2) if len(comp) else None,
                "completion_median_pct": round(float(comp.median()), 2) if len(comp) else None,
                "dropout_implied_pct": round(100.0 - float(comp.mean()), 2) if len(comp) else None,
                "within_smd_n_arms": int(len(es)),
                "within_smd_mean": round(float(es.mean()), 3) if len(es) else None,
                "within_smd_median": round(float(es.median()), 3) if len(es) else None,
                "remission_n_arms": int(len(rem)),
                "remission_mean_pct": round(float(rem.mean()), 2) if len(rem) else None,
            })
    va_summary_df = pd.DataFrame(summary_rows)
    va_summary_df.to_csv(PROC_DIR / "va_ptsd_repository_modality_summary.csv", index=False)

    # Welch tests comparing Treatment Completion % & EPC PTSD Reduction d in Military/Veteran trials
    mil_arms = arms[arms["is_military_veteran"]]
    tf_comp = mil_arms[mil_arms["modality_tier"] == "Verbal Trauma-Focused Psychotherapy"]["completion_pct"]
    emb_comp = mil_arms[mil_arms["modality_tier"] == "Active Embodied / Physical / Skill-Based"]["completion_pct"]
    vis_comp = mil_arms[mil_arms["modality_tier"] == "Visuospatial / Somatic / Dual-Task"]["completion_pct"]
    nontrauma_comp = mil_arms[mil_arms["modality_tier"] == "Non-Trauma Verbal / Mindfulness / Supportive"]["completion_pct"]

    tf_es = mil_arms[mil_arms["modality_tier"] == "Verbal Trauma-Focused Psychotherapy"]["within_smd_mean"]
    emb_es = mil_arms[mil_arms["modality_tier"] == "Active Embodied / Physical / Skill-Based"]["within_smd_mean"]
    vis_es = mil_arms[mil_arms["modality_tier"] == "Visuospatial / Somatic / Dual-Task"]["within_smd_mean"]

    va_tests = {
        "completion_embodied_vs_verbal_tf_mil": welch_t_test(emb_comp, tf_comp),
        "completion_visuospatial_vs_verbal_tf_mil": welch_t_test(vis_comp, tf_comp),
        "completion_nontrauma_vs_verbal_tf_mil": welch_t_test(nontrauma_comp, tf_comp),
        "effect_size_embodied_vs_verbal_tf_mil": welch_t_test(emb_es, tf_es),
        "effect_size_visuospatial_vs_verbal_tf_mil": welch_t_test(vis_es, tf_es),
    }

    # --- ClinicalTrials.gov API v2 Scan ---
    ct_cache = RAW_DIR / "clinicaltrials" / "veteran_kinesthetic_trials.json"
    if ct_cache.exists() and ct_cache.stat().st_size > 0:
        ct_studies = json.loads(ct_cache.read_text(encoding="utf-8"))
    else:
        ct_queries = [
            "veteran AND (woodworking OR mechanic OR automotive OR motorcycle OR makerspace OR craft)",
            "veteran AND (occupational therapy OR vocational rehabilitation OR supported employment)",
            "veteran AND (recreational therapy OR equine OR fly fishing OR sailing OR surfing OR horticulture OR garden)",
            "veteran AND (art therapy OR music therapy OR behavioral activation OR exercise OR yoga)",
        ]
        by_nct = {}
        for q in ct_queries:
            try:
                resp = requests.get(
                    "https://clinicaltrials.gov/api/v2/studies",
                    headers=HEADERS,
                    params={"query.cond": "PTSD", "query.term": q, "pageSize": 50},
                    timeout=30,
                )
                resp.raise_for_status()
                for st in resp.json().get("studies", []):
                    nct = st.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
                    if nct and nct not in by_nct:
                        by_nct[nct] = st
            except Exception as exc:
                print(f"  [WARN] ClinicalTrials query failed ({q[:40]}): {exc}")
        ct_studies = list(by_nct.values())
        ct_cache.write_text(json.dumps(ct_studies, indent=2), encoding="utf-8")

    # Filter & classify genuine hands-on/occupational/vocational/recreational/embodied veteran PTSD trials
    hands_on_kw = re.compile(
        r"\b(woodwork|mechanic|automotive|motorcycle|makerspace|craft|occupational therapy|"
        r"vocational|employment|recreation|equine|horse|horsemanship|fly[- ]?fish|sail|surf|"
        r"horticultur|garden|farm|agricult|art therapy|music|behavioral activation|exercise|"
        r"yoga|tai chi|service dog|canine|outdoor|adventure|hiking|climb|kayak|golf|cycling|running|motor|kinesthetic)\b",
        re.IGNORECASE,
    )
    ct_rows = []
    mech_ct_count = 0
    for st in ct_studies:
        ps = st.get("protocolSection", {})
        idm = ps.get("identificationModule", {})
        stm = ps.get("statusModule", {})
        dsm = ps.get("designModule", {})
        armm = ps.get("armsInterventionsModule", {})
        desc = ps.get("descriptionModule", {})
        spons = ps.get("sponsorCollaboratorsModule", {})

        nct = idm.get("nctId", "")
        title = idm.get("briefTitle", "")
        summary = desc.get("briefSummary", "")
        intvs = [i.get("name", "") for i in armm.get("interventions", [])]
        intv_str = "; ".join(intvs)
        blob = f"{title} {intv_str} {summary}"

        if not re.search(r"veteran|military|service member|combat|va\b", blob, re.IGNORECASE):
            continue
        m_kw = hands_on_kw.search(f"{title} {intv_str}")
        if not m_kw:
            continue

        # Exclude VA-CRAFT (Community Reinforcement and Family Training — acronym false positive for "craft")
        if re.search(r"\bva-?craft\b|community reinforcement and family training", f"{title} {intv_str} {summary}", re.IGNORECASE):
            continue

        # Categorize
        t_low = f"{title} {intv_str}".lower()
        if any(k in t_low for k in ["mechanic", "automotive", "motorcycle", "woodwork", "makerspace", "handcraft", "craft therapy"]):
            cat = "Skilled Mechanical / Craft"
            mech_ct_count += 1
        elif any(k in t_low for k in ["vocational", "employment", "occupational therapy"]):
            cat = "Occupational / Vocational Rehab"
        elif any(k in t_low for k in ["equine", "horse", "service dog", "canine"]):
            cat = "Animal-Assisted / Service-Dog Training"
        elif any(k in t_low for k in ["surf", "sail", "fly fish", "recreation", "outdoor", "adventure", "horticultur", "garden", "farm", "golf", "hiking"]):
            cat = "Outdoor / Recreational / Horticultural"
        elif any(k in t_low for k in ["art therapy", "music"]):
            cat = "Creative / Expressive Craft & Music"
        elif any(k in t_low for k in ["yoga", "tai chi", "exercise", "cycling", "running", "physical"]):
            cat = "Physical / Mind-Body Movement"
        else:
            cat = "Behavioral Activation / Functional Activity"

        ct_rows.append({
            "nct_id": nct,
            "category": cat,
            "status": stm.get("overallStatus", ""),
            "enrollment": dsm.get("enrollmentInfo", {}).get("count"),
            "start_year": str(stm.get("startDateStruct", {}).get("date", ""))[:4],
            "sponsor": spons.get("leadSponsor", {}).get("name", ""),
            "brief_title": title,
            "interventions": intv_str[:240],
        })

    ct_df = pd.DataFrame(ct_rows)
    if len(ct_df):
        ct_df = ct_df.sort_values(["category", "start_year"], ascending=[True, False]).reset_index(drop=True)
    ct_df.to_csv(PROC_DIR / "clinicaltrials_veteran_hands_on_pilots.csv", index=False)

    ct_by_cat = ct_df["category"].value_counts().to_dict() if len(ct_df) else {}
    print(f"  [ClinicalTrials.gov] Curated {len(ct_df)} hands-on/embodied/vocational Veteran PTSD trials (Skilled Mechanical/Craft: {mech_ct_count})")

    return {
        "va_counts": {
            "total_rcts_studies": int(len(studies)),
            "total_intervention_arms": int(len(arms)),
            "total_within_arm_outcome_rows": int(len(within)),
            "total_dichotomous_rows": int(len(dichot)),
            "military_veteran_incl_mixed_arms": int(arms["is_military_veteran"].sum()),
            "pure_military_veteran_arms": int(arms["is_pure_military_veteran"].sum()),
            "skilled_mechanical_craft_arms": int((arms["modality_tier"] == "Skilled Mechanical / Craft / Trade").sum()),
            "raw_regex_audit_hits": raw_mech_hits,
        },
        "effect_size_sign_verification": {
            "pe_arms_checked": int(len(pe_check)),
            "pe_median_smd": round(pe_median, 3),
            "interpretation": sign_note,
        },
        "modality_summary_rows": summary_rows,
        "modality_tests_military_veteran": va_tests,
        "clinicaltrials_scan": {
            "total_curated_veteran_hands_on_trials": int(len(ct_df)),
            "skilled_mechanical_craft_trials": int(mech_ct_count),
            "by_category": ct_by_cat,
        },
    }


# ---------------------------------------------------------------------------
# 1E. Publication-Grade Pure-Python SVG Figure Generators
# ---------------------------------------------------------------------------
def esc(s) -> str:
    return html.escape(str(s), quote=True)


def generate_fig1_onet_svg(onet_df: pd.DataFrame):
    """2D Scatter: Kinesthetic & Visuospatial Precision (X) vs Mechanical Diagnostic Mastery (Y)."""
    W, H = 940, 560
    ml, mr, mt, mb = 85, 220, 82, 74
    pw, ph = W - ml - mr, H - mt - mb

    x_min, x_max = -1.6, 2.3
    y_min, y_max = -1.2, 3.6

    def sx(v):
        return ml + (v - x_min) / (x_max - x_min) * pw

    def sy(v):
        return mt + ph - (v - y_min) / (y_max - y_min) * ph

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<defs><style>',
        'text { font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; }',
        '.title { font-size: 18px; font-weight: 700; fill: #0f172a; }',
        '.sub { font-size: 12px; fill: #475569; }',
        '.axis-lbl { font-size: 12.5px; font-weight: 600; fill: #1e293b; }',
        '.tick { font-size: 11px; fill: #64748b; }',
        '.pt-lbl { font-size: 10.5px; fill: #334155; }',
        '.mech-lbl { font-size: 12px; font-weight: 700; fill: #b45309; }',
        '</style></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff" rx="8"/>',
        '<text x="32" y="34" class="title">Figure 1. The Mechanic Skill Signature Across All 22 U.S. Occupation Groups (O*NET 29.1)</text>',
        '<text x="32" y="54" class="sub">Separating Skilled Diagnostic Troubleshooting &amp; 3D Visuospatial-Motor Precision from Brute Physical Labor (Color = Gross Physical Labor z)</text>',
    ]

    # Quadrant background highlight (upper-right)
    qx0, qy0 = sx(0), sy(y_max)
    parts.append(
        f'<rect x="{qx0:.1f}" y="{qy0:.1f}" width="{sx(x_max)-qx0:.1f}" height="{sy(0)-qy0:.1f}" fill="#fef3c7" fill-opacity="0.32"/>'
    )
    parts.append(
        f'<text x="{sx(x_max)-8:.1f}" y="{qy0+18:.1f}" text-anchor="end" font-size="10.5" font-weight="600" fill="#92400e">High Kinesthetic + High Diagnostic Mastery Zone</text>'
    )

    # Gridlines
    for xv in [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]:
        px = sx(xv)
        stroke = "#94a3b8" if xv == 0 else "#e2e8f0"
        sw = 1.4 if xv == 0 else 1.0
        parts.append(f'<line x1="{px:.1f}" y1="{mt}" x2="{px:.1f}" y2="{mt+ph}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(f'<text x="{px:.1f}" y="{mt+ph+18}" text-anchor="middle" class="tick">{xv:+.1f}</text>')
    for yv in [-1.0, 0.0, 1.0, 2.0, 3.0]:
        py = sy(yv)
        stroke = "#94a3b8" if yv == 0 else "#e2e8f0"
        sw = 1.4 if yv == 0 else 1.0
        parts.append(f'<line x1="{ml}" y1="{py:.1f}" x2="{ml+pw}" y2="{py:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(f'<text x="{ml-10}" y="{py+4:.1f}" text-anchor="end" class="tick">{yv:+.1f}</text>')

    parts.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="none" stroke="#cbd5e1" stroke-width="1.2"/>')
    parts.append(f'<text x="{ml+pw/2:.1f}" y="{H-24}" text-anchor="middle" class="axis-lbl">Bimanual Kinesthetic &amp; 3D Visuospatial Precision Index (O*NET z-score)</text>')
    parts.append(f'<text x="24" y="{mt+ph/2:.1f}" text-anchor="middle" class="axis-lbl" transform="rotate(-90 24 {mt+ph/2:.1f})">Deterministic Mechanical Diagnostic &amp; Repair Index (z-score)</text>')

    def color_for_phys(gz):
        if gz >= 0.8:
            return "#dc2626"  # High gross physical labor
        if gz >= 0.0:
            return "#2563eb"  # Moderate physical labor
        return "#64748b"      # Low physical / sedentary

    # Selective label offsets to keep plot clean & legible
    label_offsets = {
        20: (-12, -16, "end"),
        19: (10, 4, "start"),
        21: (10, 4, "start"),
        18: (10, 14, "start"),
        22: (10, -8, "start"),
        14: (10, 4, "start"),
        4: (10, 4, "start"),
        12: (10, 4, "start"),
        10: (10, -8, "start"),
        9: (10, 12, "start"),
        13: (10, 12, "start"),
        1: (-8, -10, "end"),
        3: (-8, 12, "end"),
        17: (-8, -8, "end"),
    }

    for _, row in onet_df.iterrows():
        code = int(row["occ_code"])
        px = sx(float(row["kinesthetic_visuospatial_z"]))
        py = sy(float(row["diagnostic_troubleshooting_z"]))
        gz = float(row["gross_physical_labor_z"])
        col = "#d97706" if code == 20 else color_for_phys(gz)
        r = 10.5 if code == 20 else 6.0
        stroke = "#78350f" if code == 20 else "#ffffff"
        sw = 2.5 if code == 20 else 1.3
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{col}" stroke="{stroke}" stroke-width="{sw}" fill-opacity="0.9"/>')
        if code == 20:
            parts.append(
                f'<text x="{px-14:.1f}" y="{py-14:.1f}" text-anchor="end" class="mech-lbl">★ Code 20: Mechanics &amp; Repair (#1 of 22)</text>'
            )
            parts.append(
                f'<text x="{px-14:.1f}" y="{py+1:.1f}" text-anchor="end" font-size="10.5" fill="#92400e">Diag z={row["diagnostic_troubleshooting_z"]:+.2f}, Kin z={row["kinesthetic_visuospatial_z"]:+.2f}</text>'
            )
        elif code in label_offsets:
            dx, dy, anchor = label_offsets[code]
            parts.append(f'<text x="{px+dx:.1f}" y="{py+dy:.1f}" text-anchor="{anchor}" class="pt-lbl">{esc(row["short_label"])}</text>')

    # Legend panel on right
    lx = ml + pw + 18
    ly = mt + 10
    parts.append(f'<rect x="{lx}" y="{ly}" width="188" height="235" fill="#f8fafc" stroke="#e2e8f0" rx="6"/>')
    parts.append(f'<text x="{lx+12}" y="{ly+22}" font-size="11.5" font-weight="700" fill="#0f172a">Legend &amp; Control</text>')
    legend_items = [
        ("#d97706", "Mechanics & Repair (Code 20)", 7),
        ("#dc2626", "High Gross Physical (z ≥ +0.8)", 5.5),
        ("#2563eb", "Moderate Physical (0 ≤ z < 0.8)", 5.5),
        ("#64748b", "Low Physical / Office (z < 0)", 5.5),
    ]
    cy = ly + 46
    for c, lbl, rad in legend_items:
        parts.append(f'<circle cx="{lx+20}" cy="{cy-4}" r="{rad}" fill="{c}"/>')
        parts.append(f'<text x="{lx+34}" y="{cy}" font-size="10.5" fill="#334155">{esc(lbl)}</text>')
        cy += 24

    mech = onet_df[onet_df["occ_code"] == 20].iloc[0]
    const = onet_df[onet_df["occ_code"] == 19].iloc[0]
    bldg = onet_df[onet_df["occ_code"] == 14].iloc[0]
    parts.append(f'<line x1="{lx+10}" y1="{cy}" x2="{lx+178}" y2="{cy}" stroke="#cbd5e1"/>')
    parts.append(f'<text x="{lx+12}" y="{cy+18}" font-size="10.5" font-weight="700" fill="#0f172a">Key Contrast (Diagnostic z)</text>')
    parts.append(f'<text x="{lx+12}" y="{cy+36}" font-size="10" fill="#b45309">Mechanics (20): {mech["diagnostic_troubleshooting_z"]:+.2f}</text>')
    parts.append(f'<text x="{lx+12}" y="{cy+52}" font-size="10" fill="#334155">Construction (19): {const["diagnostic_troubleshooting_z"]:+.2f}</text>')
    parts.append(f'<text x="{lx+12}" y="{cy+68}" font-size="10" fill="#334155">Bldg/Grounds (14): {bldg["diagnostic_troubleshooting_z"]:+.2f}</text>')

    parts.append(f'<text x="32" y="{H-6}" font-size="9.5" fill="#64748b">Source: U.S. Dept. of Labor O*NET 29.1 Importance (IM) scores aggregated by 2-digit SOC Major Group mapped to CDC NHANES Codes 1–22.</text>')
    parts.append("</svg>")
    (FIG_DIR / "fig1_onet_mechanic_skill_signature.svg").write_text("\n".join(parts), encoding="utf-8")


def generate_fig2_nhanes_svg(nhanes_res: dict):
    """Grouped bar chart + 95% CIs comparing Veteran cohorts across PTSD-overlapping symptom domains."""
    W, H = 940, 560
    ml, mr, mt, mb = 78, 36, 98, 92
    pw, ph = W - ml - mr, H - mt - mb

    groups = [
        ("Active Mechanics\n(Code 20)", "Active Mechanics (Code 20)", "#d97706"),
        ("Active Other\nBlue-Collar", "Active Other Blue-Collar", "#2563eb"),
        ("Active White-\nCollar / Service", "Active White-Collar/Service", "#0f766e"),
        ("Former/Non-Work\nMechanics", "Former/Non-Working Mechanics", "#b91c1c"),
        ("Former/Non-Work\nOther Trades", "Former/Non-Working Other Blue-Collar", "#64748b"),
    ]

    # Two side-by-side panels: Left = Mean Symptom Scores (PHQ-9, Crit-D, Crit-E); Right = Prevalence % (Mod-Severe Distress, Anhedonia, Functional Impairment)
    stats = nhanes_res["cohort_stats"]
    counts = nhanes_res["counts"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<defs><style>',
        'text { font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; }',
        '.title { font-size: 17.5px; font-weight: 700; fill: #0f172a; }',
        '.sub { font-size: 11.5px; fill: #475569; }',
        '.ptitle { font-size: 13px; font-weight: 700; fill: #1e293b; }',
        '.tick { font-size: 10.5px; fill: #64748b; }',
        '.val { font-size: 9.5px; font-weight: 600; fill: #1e293b; }',
        '.glbl { font-size: 10.5px; fill: #334155; }',
        '</style></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff" rx="8"/>',
        f'<text x="30" y="32" class="title">Figure 2. U.S. Veteran PTSD-Overlapping Symptom Clusters by Active vs. Former Trade (NHANES 2007–2014)</text>',
        f'<text x="30" y="51" class="sub">Survey-weighted means &amp; 95% CIs (Pooled n={counts["veterans_complete_phq9_and_career_occ"]:,} U.S. Veterans; Active Mechanics n={counts["veterans_active_mechanics_code20"]}, Former Mechanics n={counts["veterans_former_nonworking_mechanics_code20"]})</text>',
    ]

    # Top Legend
    lx = 30
    for short_lbl, key, col in groups:
        n_g = stats[key]["n"]
        lbl_flat = short_lbl.replace("\n", " ") + f" (n={n_g})"
        parts.append(f'<rect x="{lx}" y="64" width="11" height="11" fill="{col}" rx="2"/>')
        parts.append(f'<text x="{lx+15}" y="73.5" font-size="10.2" fill="#334155">{esc(lbl_flat)}</text>')
        lx += 176 if len(lbl_flat) < 28 else 192

    # Panel A: Left (PHQ-9 Total, Crit-D Anhedonia/Mood, Crit-E Sleep/Conc/Psychomotor)
    p1_x, p1_w = 68, 400
    p2_x, p2_w = 524, 386
    top_y, bot_y = 122, 466
    ch = bot_y - top_y

    # Panel A
    parts.append(f'<text x="{p1_x+p1_w/2:.1f}" y="108" text-anchor="middle" class="ptitle">A. Mean Symptom Severity Scores (Weighted, ±95% CI)</text>')
    y1_max = 7.5
    def sy1(v):
        return bot_y - (v / y1_max) * ch

    for yv in [0, 1.5, 3.0, 4.5, 6.0, 7.5]:
        py = sy1(yv)
        parts.append(f'<line x1="{p1_x}" y1="{py:.1f}" x2="{p1_x+p1_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{p1_x-8}" y="{py+3.5:.1f}" text-anchor="end" class="tick">{yv:.1f}</text>')
    parts.append(f'<line x1="{p1_x}" y1="{bot_y}" x2="{p1_x+p1_w}" y2="{bot_y}" stroke="#94a3b8" stroke-width="1.3"/>')

    p1_metrics = [
        ("PHQ-9 Total\n(0–27)", "phq9_total"),
        ("Criterion D Analog\nAnhedonia+Mood (0–6)", "crit_d_anhedonia_mood"),
        ("Criterion E Analog\nSleep/Conc/Motor (0–9)", "crit_e_arousal_sleep_conc"),
    ]
    cw1 = p1_w / len(p1_metrics)
    bw1 = 19
    for mi, (mlbl, mkey) in enumerate(p1_metrics):
        cx = p1_x + mi * cw1 + cw1 / 2
        start_x = cx - (len(groups) * (bw1 + 3)) / 2
        for gi, (_, gkey, col) in enumerate(groups):
            st = stats[gkey]["weighted"][mkey]
            val = st["mean"] or 0.0
            lo = max(0.0, st["ci_low"] or 0.0)
            hi = min(y1_max, st["ci_high"] or val)
            bx = start_x + gi * (bw1 + 3)
            by = sy1(min(val, y1_max))
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw1}" height="{bot_y-by:.1f}" fill="{col}" rx="2" fill-opacity="0.9"/>')
            # Error bar
            ex = bx + bw1 / 2
            parts.append(f'<line x1="{ex:.1f}" y1="{sy1(lo):.1f}" x2="{ex:.1f}" y2="{sy1(hi):.1f}" stroke="#0f172a" stroke-width="1.1"/>')
            parts.append(f'<line x1="{ex-3:.1f}" y1="{sy1(hi):.1f}" x2="{ex+3:.1f}" y2="{sy1(hi):.1f}" stroke="#0f172a" stroke-width="1.1"/>')
            parts.append(f'<text x="{ex:.1f}" y="{sy1(hi)-4:.1f}" text-anchor="middle" class="val">{val:.2f}</text>')
        for li, ln in enumerate(mlbl.split("\n")):
            parts.append(f'<text x="{cx:.1f}" y="{bot_y+18+li*14}" text-anchor="middle" class="glbl">{esc(ln)}</text>')

    # Panel B: Prevalence %
    parts.append(f'<text x="{p2_x+p2_w/2:.1f}" y="108" text-anchor="middle" class="ptitle">B. Clinical Prevalence % (Weighted, ±95% CI)</text>')
    y2_max = 45.0
    def sy2(v):
        return bot_y - (v / y2_max) * ch

    for yv in [0, 10, 20, 30, 40]:
        py = sy2(yv)
        parts.append(f'<line x1="{p2_x}" y1="{py:.1f}" x2="{p2_x+p2_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{p2_x-8}" y="{py+3.5:.1f}" text-anchor="end" class="tick">{yv}%</text>')
    parts.append(f'<line x1="{p2_x}" y1="{bot_y}" x2="{p2_x+p2_w}" y2="{bot_y}" stroke="#94a3b8" stroke-width="1.3"/>')

    p2_metrics = [
        ("Mod-Severe Distress\n(PHQ-9 ≥ 10)", "mod_severe_distress"),
        ("Any Anhedonia\n(DPQ010 ≥ 1)", "anhedonia_any"),
        ("Functional Impairment\n(DPQ100 ≥ 1)", "func_impairment_any"),
    ]
    cw2 = p2_w / len(p2_metrics)
    bw2 = 18
    for mi, (mlbl, mkey) in enumerate(p2_metrics):
        cx = p2_x + mi * cw2 + cw2 / 2
        start_x = cx - (len(groups) * (bw2 + 3)) / 2
        for gi, (_, gkey, col) in enumerate(groups):
            st = stats[gkey]["weighted"][mkey]
            val = (st["mean"] or 0.0) * 100.0
            lo = max(0.0, (st["ci_low"] or 0.0) * 100.0)
            hi = min(y2_max, (st["ci_high"] or 0.0) * 100.0)
            bx = start_x + gi * (bw2 + 3)
            by = sy2(min(val, y2_max))
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw2}" height="{bot_y-by:.1f}" fill="{col}" rx="2" fill-opacity="0.9"/>')
            ex = bx + bw2 / 2
            parts.append(f'<line x1="{ex:.1f}" y1="{sy2(lo):.1f}" x2="{ex:.1f}" y2="{sy2(hi):.1f}" stroke="#0f172a" stroke-width="1.1"/>')
            parts.append(f'<line x1="{ex-3:.1f}" y1="{sy2(hi):.1f}" x2="{ex+3:.1f}" y2="{sy2(hi):.1f}" stroke="#0f172a" stroke-width="1.1"/>')
            parts.append(f'<text x="{ex:.1f}" y="{sy2(hi)-4:.1f}" text-anchor="middle" class="val">{val:.1f}%</text>')
        for li, ln in enumerate(mlbl.split("\n")):
            parts.append(f'<text x="{cx:.1f}" y="{bot_y+18+li*14}" text-anchor="middle" class="glbl">{esc(ln)}</text>')

    parts.append(f'<text x="30" y="{H-12}" font-size="9.5" fill="#64748b">Source: CDC NHANES 2007–2014 (Cycles E–H, 8-year MEC weights). Error bars show 95% confidence intervals (Kish effective-N weighted SE).</text>')
    parts.append("</svg>")
    (FIG_DIR / "fig2_nhanes_veteran_mental_health.svg").write_text("\n".join(parts), encoding="utf-8")


def generate_fig3_va_svg(va_res: dict):
    """Two-panel chart: Panel A = Trial Arm Evidence Gap (All vs Military/Veteran); Panel B = Adherence % vs Effect Size in Military/Veteran RCTs."""
    W, H = 940, 540
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        '<defs><style>',
        'text { font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; }',
        '.title { font-size: 17.5px; font-weight: 700; fill: #0f172a; }',
        '.sub { font-size: 11.5px; fill: #475569; }',
        '.ptitle { font-size: 13px; font-weight: 700; fill: #1e293b; }',
        '.tick { font-size: 10.5px; fill: #64748b; }',
        '.lbl { font-size: 10.5px; fill: #1e293b; }',
        '.val { font-size: 10.5px; font-weight: 700; fill: #0f172a; }',
        '</style></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff" rx="8"/>',
        f'<text x="30" y="32" class="title">Figure 3. VA National Center for PTSD Repository: The Clinical White-Space Gap &amp; Modality Retention</text>',
        f'<text x="30" y="51" class="sub">Official VA/AHRQ PTSD-Repository ({va_res["va_counts"]["total_rcts_studies"]} RCTs, {va_res["va_counts"]["total_intervention_arms"]:,} Arms; Military/Veteran incl. Mixed = {va_res["va_counts"]["military_veteran_incl_mixed_arms"]} Arms)</text>',
    ]

    rows_all = {r["modality_tier"]: r for r in va_res["modality_summary_rows"] if r["scope"] == "All RCTs"}
    rows_mil = {r["modality_tier"]: r for r in va_res["modality_summary_rows"] if r["scope"] == "Military/Veteran (incl. Mixed)"}

    # Panel A: Horizontal bar chart of Trial Arm Counts (Military/Veteran + All RCTs)
    tiers_a = [
        ("Verbal Trauma-Focused Psychotherapy", "Verbal Trauma-Focused", "#2563eb"),
        ("Control / Waitlist / Placebo / TAU", "Control / Waitlist / TAU", "#94a3b8"),
        ("Non-Trauma Verbal / Mindfulness / Supportive", "Non-Trauma / Mindfulness", "#0d9488"),
        ("Pharmacotherapy & Biologic", "Pharmacotherapy / Biologic", "#7c3aed"),
        ("Visuospatial / Somatic / Dual-Task", "Visuospatial / Somatic", "#0284c7"),
        ("Active Embodied / Physical / Skill-Based", "Embodied / Physical / Skill", "#16a34a"),
        ("Skilled Mechanical / Craft / Trade", "★ Mechanical / Craft Trades", "#dc2626"),
    ]

    p1_x, p1_y, p1_w = 198, 108, 255
    parts.append('<text x="240" y="88" text-anchor="middle" class="ptitle">A. RCT Arm Volume (All vs. Military/Vet)</text>')
    max_arms = max(rows_all[t[0]]["n_arms"] for t in tiers_a)
    row_h = 52
    for idx, (tier_key, short_lbl, col) in enumerate(tiers_a):
        y0 = p1_y + idx * row_h
        n_all = rows_all[tier_key]["n_arms"]
        n_mil = rows_mil[tier_key]["n_arms"]
        w_all = (n_all / max(max_arms, 1)) * p1_w
        w_mil = (n_mil / max(max_arms, 1)) * p1_w

        lbl_cls = 'font-weight="700" fill="#b91c1c"' if "Mechanical" in short_lbl else 'fill="#1e293b"'
        parts.append(f'<text x="{p1_x-10}" y="{y0+18}" text-anchor="end" font-size="11" {lbl_cls}>{esc(short_lbl)}</text>')
        parts.append(f'<rect x="{p1_x}" y="{y0+2}" width="{max(w_all, 2):.1f}" height="15" fill="{col}" fill-opacity="0.32" rx="2"/>')
        parts.append(f'<rect x="{p1_x}" y="{y0+19}" width="{max(w_mil, 2):.1f}" height="15" fill="{col}" fill-opacity="0.95" rx="2"/>')
        if n_all == 0:
            parts.append(f'<text x="{p1_x+8}" y="{y0+21}" font-size="11" font-weight="700" fill="#b91c1c">0 RCT arms (Total Clinical Gap!)</text>')
        else:
            parts.append(f'<text x="{p1_x+w_all+6:.1f}" y="{y0+14}" font-size="10" fill="#475569">All: {n_all}</text>')
            parts.append(f'<text x="{p1_x+w_mil+6:.1f}" y="{y0+31}" font-size="10.2" font-weight="700" fill="#0f172a">Mil/Vet: {n_mil}</text>')

    # Panel B: Military/Veteran Treatment Completion % vs Mean Within-Arm EPC PTSD Reduction (Cohen's d)
    p2_x, p2_y, p2_w, p2_h = 545, 114, 355, 325
    parts.append(f'<text x="{p2_x+p2_w/2:.1f}" y="88" text-anchor="middle" class="ptitle">B. Military/Veteran RCTs: Completion vs. Effect Size</text>')

    # Axes: X = Treatment Completion % (55 to 95), Y = Mean Within-Arm EPC Reduction d (0.2 to 1.6)
    x_lo, x_hi = 55.0, 96.0
    y_lo, y_hi = 0.2, 1.6
    def sx(v):
        return p2_x + (v - x_lo) / (x_hi - x_lo) * p2_w
    def sy(v):
        return p2_y + p2_h - (v - y_lo) / (y_hi - y_lo) * p2_h

    for xv in [60, 70, 80, 90]:
        px = sx(xv)
        parts.append(f'<line x1="{px:.1f}" y1="{p2_y}" x2="{px:.1f}" y2="{p2_y+p2_h}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{px:.1f}" y="{p2_y+p2_h+16}" text-anchor="middle" class="tick">{xv}%</text>')
    for yv in [0.4, 0.6, 0.8, 1.0, 1.2, 1.4]:
        py = sy(yv)
        parts.append(f'<line x1="{p2_x}" y1="{py:.1f}" x2="{p2_x+p2_w}" y2="{py:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{p2_x-8}" y="{py+3.5:.1f}" text-anchor="end" class="tick">{yv:.1f}</text>')
    parts.append(f'<rect x="{p2_x}" y="{p2_y}" width="{p2_w}" height="{p2_h}" fill="none" stroke="#cbd5e1" stroke-width="1.2"/>')
    parts.append(f'<text x="{p2_x+p2_w/2:.1f}" y="{p2_y+p2_h+38}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b">Mean Treatment Completion Rate (%)</text>')
    parts.append(f'<text x="{p2_x-40}" y="{p2_y+p2_h/2:.1f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b" transform="rotate(-90 {p2_x-40} {p2_y+p2_h/2:.1f})">Mean Within-Arm PTSD Reduction (EPC Cohen\'s d)</text>')

    # Target zone box (upper-right hypothesis zone)
    tx1, ty1 = sx(82), sy(1.52)
    parts.append(f'<rect x="{tx1:.1f}" y="{ty1:.1f}" width="{sx(95)-tx1:.1f}" height="{sy(0.95)-ty1:.1f}" fill="#fef3c7" fill-opacity="0.45" stroke="#d97706" stroke-dasharray="4,3" rx="4"/>')
    parts.append(f'<text x="{(tx1+sx(95))/2:.1f}" y="{ty1+16:.1f}" text-anchor="middle" font-size="9.8" font-weight="700" fill="#92400e">Target Zone:</text>')
    parts.append(f'<text x="{(tx1+sx(95))/2:.1f}" y="{ty1+29:.1f}" text-anchor="middle" font-size="9.5" fill="#92400e">Chuck Protocol</text>')

    b_tiers = [
        ("Verbal Trauma-Focused Psychotherapy", "Verbal Trauma-Focused", "#2563eb", -10, -14),
        ("Visuospatial / Somatic / Dual-Task", "Visuospatial / Somatic", "#0284c7", 12, -10),
        ("Active Embodied / Physical / Skill-Based", "Embodied / Skill-Based", "#16a34a", 10, 4),
        ("Non-Trauma Verbal / Mindfulness / Supportive", "Non-Trauma / Mindfulness", "#0d9488", -10, 18),
        ("Pharmacotherapy & Biologic", "Pharm / Biologic", "#7c3aed", 10, 14),
        ("Control / Waitlist / Placebo / TAU", "Control / TAU", "#64748b", 10, 4),
    ]
    for tier_key, short_lbl, col, dx, dy in b_tiers:
        r = rows_mil[tier_key]
        comp = r["completion_mean_pct"]
        es = r["within_smd_mean"]
        if comp is None or es is None:
            continue
        px = sx(max(x_lo + 1, min(x_hi - 1, comp)))
        py = sy(max(y_lo + 0.03, min(y_hi - 0.03, es)))
        rad = max(6.0, min(16.0, 4.5 + math.sqrt(r["n_arms"]) * 0.7))
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rad:.1f}" fill="{col}" fill-opacity="0.85" stroke="#ffffff" stroke-width="1.8"/>')
        anchor = "end" if dx < 0 else "start"
        parts.append(f'<text x="{px+dx:.1f}" y="{py+dy:.1f}" text-anchor="{anchor}" font-size="10.2" font-weight="700" fill="{col}">{esc(short_lbl)}</text>')
        parts.append(f'<text x="{px+dx:.1f}" y="{py+dy+12:.1f}" text-anchor="{anchor}" font-size="9.2" fill="#475569">{comp:.1f}% comp | d=+{es:.2f}</text>')

    parts.append(f'<text x="30" y="{H-14}" font-size="9.5" fill="#64748b">Source: VA National Center for PTSD Standardized Data Repository (ptsd-va.data.socrata.com, queried 2026). Bubble size proportional to √(Mil/Vet arm count).</text>')
    parts.append("</svg>")
    (FIG_DIR / "fig3_va_ptsd_repository_landscape.svg").write_text("\n".join(parts), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main Orchestration
# ---------------------------------------------------------------------------
def main():
    self_test_stats()
    onet_df = run_onet_module()
    nhanes_res = run_nhanes_module(onet_df)
    va_res = run_va_ptsd_and_trials_module()

    print("\n--- STEP 1E: Generating Publication-Grade Vector SVG Figures ---")
    generate_fig1_onet_svg(onet_df)
    generate_fig2_nhanes_svg(nhanes_res)
    generate_fig3_va_svg(va_res)
    print("[OK] Wrote 3 SVG figures to figures/")

    # Build master results_summary.json
    mech_onet = onet_df[onet_df["occ_code"] == 20].iloc[0].to_dict()
    top5_onet = onet_df.sort_values("mechanic_composite_z", ascending=False).head(6)[
        ["occ_code", "short_label", "occupation_group", "mechanic_composite_z", "diagnostic_troubleshooting_z", "kinesthetic_visuospatial_z", "gross_physical_labor_z", "net_skill_over_brute_labor_z"]
    ].to_dict(orient="records")

    summary = {
        "project": "Chuck Honor — Kinesthetic & Mechanical Skills Training Potential for PTSD Easement in Veterans",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "onet_summary": {
            "mechanic_code20_profile": {k: (float(v) if isinstance(v, (np.floating, float)) else int(v) if isinstance(v, (np.integer, int)) else v) for k, v in mech_onet.items()},
            "top6_occupations_by_mechanic_composite": top5_onet,
        },
        "nhanes_summary": nhanes_res,
        "va_ptsd_and_trials_summary": va_res,
    }

    out_json = PROC_DIR / "results_summary.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved complete structured results to {out_json}")

    # Quick console recap of headline empirical results
    print("\n=== HEADLINE EMPIRICAL RECAP ===")
    cs = nhanes_res["cohort_stats"]
    for g in ["Active Mechanics (Code 20)", "Active Other Blue-Collar", "Active White-Collar/Service", "Former/Non-Working Mechanics", "All Career Mechanics (Active + Former)"]:
        w = cs[g]["weighted"]
        print(
            f"  {g:38s} | n={cs[g]['n']:4d} | PHQ-9={w['phq9_total']['mean']:.2f} "
            f"| Crit-D={w['crit_d_anhedonia_mood']['mean']:.2f} "
            f"| Crit-E={w['crit_e_arousal_sleep_conc']['mean']:.2f} "
            f"| ModSev={100*w['mod_severe_distress']['mean']:.1f}% "
            f"| FuncImp={100*w['func_impairment_any']['mean']:.1f}%"
        )
    print("\n=== VA PTSD-REPOSITORY (MILITARY/VETERAN INCL. MIXED) ===")
    for r in va_res["modality_summary_rows"]:
        if r["scope"] == "Military/Veteran (incl. Mixed)":
            print(
                f"  {r['modality_tier']:45s} | arms={r['n_arms']:3d} | comp={r['completion_mean_pct']} "
                f"| EPC_d={r['within_smd_mean']} | remiss={r['remission_mean_pct']}"
            )


if __name__ == "__main__":
    main()
