#!/usr/bin/env python3
"""
Publication-Readiness Sensitivity Analyses & 300-DPI Figure Rasterization
=========================================================================
1. Rasterizes figures/fig1..fig3.svg -> 300-DPI PNGs via PyMuPDF (pymupdf).
2. Study 1 (CDC NHANES 2007-2014, Waves E-H): Exact NCHS subpopulation-domain
   Taylor-series linearized variance estimation accounting for complex survey
   strata (SDMVSTRA) and primary sampling units (SDMVPSU) with design df = #PSUs - #Strata.
3. Study 2 (VA PTSD-Repository): Study-clustered (CR1 by ptsdpubs_id) unweighted
   and sample-size-weighted (arm_n) regressions comparing completion % and
   AHRQ EPC Cohen's d across modality tiers in Military/Veteran trials.

Saves structured output to data/processed/sensitivity_checks_summary.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
RAW_NHANES = ROOT / "data" / "raw" / "nhanes"
PROC = ROOT / "data" / "processed"
FIGS = ROOT / "figures"

BLUE_COLLAR_OTHER_CODES = {14, 18, 19, 21, 22}
PROTECTIVE_CODES = {12}


# ---------------------------------------------------------------------------
# Pure-Python Exact Student-t p-value (verified against scipy)
# ---------------------------------------------------------------------------
def betacf(a: float, b: float, x: float) -> float:
    maxit, eps, fpmin = 200, 3.0e-12, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (fpmin if abs(d) < fpmin else d)
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (fpmin if abs(d) < fpmin else d)
        c = 1.0 + aa / c
        c = fpmin if abs(c) < fpmin else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (fpmin if abs(d) < fpmin else d)
        c = 1.0 + aa / c
        c = fpmin if abs(c) < fpmin else c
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
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * betacf(a, b, x) / a
    return 1.0 - bt * betacf(b, a, 1.0 - x) / b


def student_t_pvalue(t_stat: float, df: float) -> float:
    if df <= 0 or not math.isfinite(t_stat):
        return float("nan")
    x = df / (df + t_stat * t_stat)
    return max(0.0, min(1.0, betai(0.5 * df, 0.5, x)))


def t_crit_95(df: float) -> float:
    """Binary search exact two-sided 95% Student-t critical value."""
    lo, hi = 1.95996, 12.71
    for _ in range(50):
        mid = (lo + hi) / 2.0
        if student_t_pvalue(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def clean_sas_xpt_zeros(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.select_dtypes(include=[np.number]).columns:
        s = df[col]
        df[col] = s.where(s.abs() >= 1e-30, 0.0)
    return df


# ---------------------------------------------------------------------------
# 1. Rasterize Vector SVGs -> 300-DPI Publication PNGs
# ---------------------------------------------------------------------------
def rasterize_figures_300dpi() -> list[dict]:
    print("--- Step 1.1: Rasterizing 3 SVG Figures to 300-DPI PNGs ---")
    svgs = [
        ("fig1_onet_mechanic_skill_signature.svg", "fig1_onet_mechanic_skill_signature_300dpi.png"),
        ("fig2_nhanes_veteran_mental_health.svg", "fig2_nhanes_veteran_mental_health_300dpi.png"),
        ("fig3_va_ptsd_repository_landscape.svg", "fig3_va_ptsd_repository_landscape_300dpi.png"),
    ]
    out = []
    for src_name, dst_name in svgs:
        src = FIGS / src_name
        dst = FIGS / dst_name
        doc = pymupdf.open(src)
        pix = doc[0].get_pixmap(dpi=300, alpha=False)
        pix.save(str(dst))
        info = {"source": src_name, "png": dst_name, "width_px": pix.width, "height_px": pix.height, "bytes": dst.stat().st_size}
        out.append(info)
        print(f"  [OK] {dst_name}: {pix.width}x{pix.height} px ({dst.stat().st_size:,} bytes)")
    return out


# ---------------------------------------------------------------------------
# 2. Exact NCHS Complex Survey Taylor-Series Linearization (NHANES 2007-2014)
# ---------------------------------------------------------------------------
def taylor_meat(scores: np.ndarray, strata: np.ndarray, psu: np.ndarray) -> tuple[np.ndarray, int, int, int]:
    """Stratified PSU-clustered Taylor sandwich meat across FULL design (n_strata, n_psus, df)."""
    k = scores.shape[1]
    meat = np.zeros((k, k), dtype=float)
    df_df = pd.DataFrame({"stratum": strata, "psu": psu})
    n_strata = 0
    n_psus = 0
    singleton_strata = 0

    for st_val, idxs in df_df.groupby("stratum").groups.items():
        idx_arr = np.asarray(idxs, dtype=int)
        psu_sub = psu[idx_arr]
        uniq_psus = np.unique(psu_sub)
        n_h = len(uniq_psus)
        n_strata += 1
        n_psus += n_h
        if n_h < 2:
            singleton_strata += 1
            continue
        u_list = []
        for c in uniq_psus:
            c_idx = idx_arr[psu_sub == c]
            u_list.append(np.sum(scores[c_idx], axis=0))
        U = np.vstack(u_list)  # (n_h, k)
        u_bar = np.mean(U, axis=0, keepdims=True)
        diff = U - u_bar
        meat += (n_h / (n_h - 1.0)) * (diff.T @ diff)

    design_df = n_psus - n_strata
    return meat, n_strata, n_psus, design_df


def svy_domain_wls_taylor(
    full_df: pd.DataFrame,
    domain_mask: np.ndarray,
    y_col: str,
    x_cols: list[str],
    weight_col: str = "wt8yr",
) -> dict:
    """Exact NCHS Binder (1983) / Stata svy, subpop(): regress Taylor-linearized WLS."""
    n_all = len(full_df)
    w = full_df[weight_col].to_numpy(dtype=float)
    strata = full_df["stratum_key"].to_numpy()
    psu = full_df["SDMVPSU"].to_numpy()

    y_all = full_df[y_col].to_numpy(dtype=float)
    X_sub_cols = [full_df[c].to_numpy(dtype=float) for c in x_cols]
    X_all = np.column_stack([np.ones(n_all)] + X_sub_cols) if x_cols else np.ones((n_all, 1))
    names = ["Intercept"] + list(x_cols)

    valid_dom = domain_mask & np.isfinite(w) & (w > 0) & np.isfinite(y_all) & np.all(np.isfinite(X_all), axis=1)
    d = valid_dom.astype(float)
    n_dom = int(np.sum(valid_dom))

    # Replace NaNs outside domain with 0 so matrix products stay finite
    y_safe = np.where(valid_dom, y_all, 0.0)
    X_safe = np.where(valid_dom[:, None], X_all, 0.0)
    wd = w * d

    # Weighted least squares on domain
    XtWX = (X_safe.T * wd) @ X_safe
    XtWy = (X_safe.T * wd) @ y_safe
    A_inv = np.linalg.pinv(XtWX)
    beta = A_inv @ XtWy

    resid = np.where(valid_dom, y_safe - X_safe @ beta, 0.0)
    scores = X_safe * (wd * resid)[:, None]  # zero outside domain, preserves full design PSU/strata

    G, n_strata, n_psus, design_df = taylor_meat(scores, strata, psu)
    cov = A_inv @ G @ A_inv
    se = np.sqrt(np.maximum(np.diag(cov), 1e-30))
    t_stats = beta / se
    t_crit = t_crit_95(design_df)

    terms = {}
    for i, nm in enumerate(names):
        b_i = float(beta[i])
        se_i = float(se[i])
        p_i = student_t_pvalue(float(t_stats[i]), design_df)
        terms[nm] = {
            "beta": round(b_i, 5),
            "se_taylor": round(se_i, 5),
            "t": round(float(t_stats[i]), 4),
            "df_design": int(design_df),
            "p_taylor": round(float(p_i), 6),
            "ci_low": round(b_i - t_crit * se_i, 5),
            "ci_high": round(b_i + t_crit * se_i, 5),
        }
    return {"n_domain": n_dom, "n_strata": n_strata, "n_psus": n_psus, "df_design": design_df, "terms": terms}


def run_nhanes_taylor_sensitivity() -> dict:
    print("\n--- Step 1.2: Computing NCHS Complex-Survey Taylor-Linearized Sensitivity (NHANES 2007-2014) ---")
    onet = pd.read_csv(PROC / "onet_22_occupations_mechanic_skill_signature.csv")[
        ["occ_code", "gross_physical_labor_z", "mechanic_composite_z", "diagnostic_troubleshooting_z"]
    ]
    waves = [
        (2007, "E", "2007-2008", "DMQMILIT"),
        (2009, "F", "2009-2010", "DMQMILIT"),
        (2011, "G", "2011-2012", "DMQMILIZ"),
        (2013, "H", "2013-2014", "DMQMILIZ"),
    ]
    dpq_items = [f"DPQ0{i}0" for i in range(1, 10)]
    frames = []
    for yr, sfx, label, mil_col in waves:
        dem = clean_sas_xpt_zeros(pd.read_sas(RAW_NHANES / f"DEMO_{sfx}.xpt", format="xport"))
        ocq = clean_sas_xpt_zeros(pd.read_sas(RAW_NHANES / f"OCQ_{sfx}.xpt", format="xport"))
        dpq = clean_sas_xpt_zeros(pd.read_sas(RAW_NHANES / f"DPQ_{sfx}.xpt", format="xport"))
        m = dem.merge(ocq, on="SEQN", how="left").merge(dpq, on="SEQN", how="left")
        m["cycle"] = label
        m["stratum_key"] = label + "_" + m["SDMVSTRA"].astype(int).astype(str)
        m["veteran"] = np.where(m[mil_col] == 1, 1.0, np.where(m[mil_col] == 2, 0.0, np.nan))
        frames.append(m)

    full = pd.concat(frames, ignore_index=True)
    # Keep full MEC-examined design universe (WTMEC2YR > 0 and valid SDMVSTRA/SDMVPSU)
    design_df_full = full[(full["WTMEC2YR"] > 0) & full["SDMVSTRA"].notna() & full["SDMVPSU"].notna()].copy()
    design_df_full["wt8yr"] = design_df_full["WTMEC2YR"] / 4.0

    for col in dpq_items + ["DPQ100"]:
        design_df_full[col] = pd.to_numeric(design_df_full[col], errors="coerce")
        design_df_full.loc[(design_df_full[col] > 3) | (design_df_full[col] < 0), col] = np.nan

    valid_9 = design_df_full[dpq_items].notna().all(axis=1)
    design_df_full["phq9_total"] = np.where(valid_9, design_df_full[dpq_items].sum(axis=1), np.nan)
    design_df_full["mod_severe_distress"] = np.where(design_df_full["phq9_total"].notna(), (design_df_full["phq9_total"] >= 10).astype(float), np.nan)
    design_df_full["anhedonia_score"] = design_df_full["DPQ010"]
    design_df_full["crit_d_anhedonia_mood"] = design_df_full["DPQ010"] + design_df_full["DPQ020"]
    design_df_full["crit_e_arousal_sleep_conc"] = design_df_full["DPQ030"] + design_df_full["DPQ070"] + design_df_full["DPQ080"]
    design_df_full["dpq100_clean"] = design_df_full["DPQ100"]
    design_df_full.loc[(design_df_full["phq9_total"] == 0) & design_df_full["dpq100_clean"].isna(), "dpq100_clean"] = 0.0
    design_df_full["func_impairment_any"] = np.where(design_df_full["dpq100_clean"].notna(), (design_df_full["dpq100_clean"] >= 1).astype(float), np.nan)

    for col in ["OCD241", "OCD392"]:
        design_df_full[col] = pd.to_numeric(design_df_full[col], errors="coerce")
        design_df_full.loc[(design_df_full[col] < 1) | (design_df_full[col] > 23), col] = np.nan

    design_df_full["currently_working"] = design_df_full["OCD150"].isin([1, 2]).astype(float)
    design_df_full["curr_occ"] = np.where(design_df_full["currently_working"] == 1, design_df_full["OCD241"], np.nan)
    design_df_full["career_occ"] = design_df_full["OCD392"].combine_first(design_df_full["OCD241"])
    design_df_full["male"] = (design_df_full["RIAGENDR"] == 1).astype(float)
    design_df_full["age"] = pd.to_numeric(design_df_full["RIDAGEYR"], errors="coerce")
    design_df_full["pir"] = pd.to_numeric(design_df_full["INDFMPIR"], errors="coerce")
    design_df_full.loc[(design_df_full["pir"] < 0) | (design_df_full["pir"] > 5.01), "pir"] = np.nan

    design_df_full = design_df_full.merge(
        onet.rename(columns={c: f"career_{c}" for c in onet.columns if c != "occ_code"}),
        left_on="career_occ", right_on="occ_code", how="left"
    ).drop(columns=["occ_code"])

    design_df_full["active_mechanic"] = ((design_df_full["curr_occ"] == 20) & (design_df_full["currently_working"] == 1)).astype(float)
    design_df_full["former_mechanic"] = ((design_df_full["career_occ"] == 20) & (design_df_full["currently_working"] == 0)).astype(float)
    design_df_full["is_active_mech_vs_former"] = np.where(
        design_df_full["active_mechanic"] == 1, 1.0,
        np.where(design_df_full["former_mechanic"] == 1, 0.0, np.nan)
    )

    is_vet_adult = (design_df_full["RIDAGEYR"] >= 18) & (design_df_full["veteran"] == 1)

    # 1. Domain means with Taylor SEs
    cohort_masks = {
        "Active Mechanics (Code 20)": (is_vet_adult & (design_df_full["active_mechanic"] == 1)).to_numpy(),
        "Active Other Blue-Collar": (is_vet_adult & (design_df_full["currently_working"] == 1) & design_df_full["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES)).to_numpy(),
        "Active White-Collar/Service": (is_vet_adult & (design_df_full["currently_working"] == 1) & design_df_full["curr_occ"].isin(range(1, 23)) & (~design_df_full["curr_occ"].isin(BLUE_COLLAR_OTHER_CODES | PROTECTIVE_CODES | {20}))).to_numpy(),
        "Former/Non-Working Mechanics": (is_vet_adult & (design_df_full["former_mechanic"] == 1)).to_numpy(),
    }
    domain_means = {}
    for cname, mask in cohort_masks.items():
        domain_means[cname] = {}
        for outc in ["phq9_total", "crit_d_anhedonia_mood", "anhedonia_score", "crit_e_arousal_sleep_conc", "mod_severe_distress", "func_impairment_any"]:
            r = svy_domain_wls_taylor(design_df_full, mask, outc, [])
            domain_means[cname][outc] = {"n": r["n_domain"], **r["terms"]["Intercept"]}

    # 2. Survey-design-adjusted Active vs. Former Mechanics two-group contrasts
    mech_pair_mask = (is_vet_adult & design_df_full["is_active_mech_vs_former"].notna()).to_numpy()
    active_vs_former_taylor = {}
    for outc in ["phq9_total", "crit_d_anhedonia_mood", "anhedonia_score", "mod_severe_distress", "func_impairment_any"]:
        r = svy_domain_wls_taylor(design_df_full, mech_pair_mask, outc, ["is_active_mech_vs_former"])
        active_vs_former_taylor[outc] = {"n": r["n_domain"], "df_design": r["df_design"], **r["terms"]["is_active_mech_vs_former"]}

    # 3. Model 1 (All civilian-occ veterans) Taylor-linearized multivariable regression
    vet_civ_mask = (is_vet_adult & design_df_full["career_occ"].isin(range(1, 23))).to_numpy()
    m1_cols = ["active_mechanic", "former_mechanic", "currently_working", "age", "male", "pir", "career_gross_physical_labor_z"]
    model1_taylor = {}
    for outc in ["phq9_total", "crit_d_anhedonia_mood", "crit_e_arousal_sleep_conc", "mod_severe_distress", "func_impairment_any"]:
        model1_taylor[outc] = svy_domain_wls_taylor(design_df_full, vet_civ_mask, outc, m1_cols)

    meta_sample = model1_taylor["phq9_total"]
    print(f"  [OK] NCHS Design Universe: {len(design_df_full):,} MEC-examined persons | Strata={meta_sample['n_strata']} | PSUs={meta_sample['n_psus']} | Design df={meta_sample['df_design']}")
    for outc in ["anhedonia_score", "crit_d_anhedonia_mood", "mod_severe_distress", "func_impairment_any"]:
        v = active_vs_former_taylor[outc]
        print(f"  [Taylor Active vs Former Mech] {outc:24s}: diff={v['beta']:+.4f} (SE={v['se_taylor']:.4f}, t={v['t']:.2f}, df={v['df_design']}, p={v['p_taylor']:.4f})")
    for outc in ["phq9_total", "crit_d_anhedonia_mood", "mod_severe_distress"]:
        cw = model1_taylor[outc]["terms"]["currently_working"]
        am = model1_taylor[outc]["terms"]["active_mechanic"]
        fm = model1_taylor[outc]["terms"]["former_mechanic"]
        print(
            f"  [Taylor Model 1 n={model1_taylor[outc]['n_domain']}] {outc:22s}: "
            f"working={cw['beta']:+.3f}(p={cw['p_taylor']:.4f}) | "
            f"act_mech={am['beta']:+.4f}(SE={am['se_taylor']:.4f},p={am['p_taylor']:.4f}) | "
            f"frm_mech={fm['beta']:+.4f}(p={fm['p_taylor']:.4f})"
        )

    return {
        "design_metadata": {
            "n_mec_design_universe": int(len(design_df_full)),
            "n_strata": int(meta_sample["n_strata"]),
            "n_psus": int(meta_sample["n_psus"]),
            "df_design": int(meta_sample["df_design"]),
        },
        "domain_means_taylor": domain_means,
        "active_vs_former_mechanics_taylor": active_vs_former_taylor,
        "model1_all_veterans_taylor": model1_taylor,
    }


# ---------------------------------------------------------------------------
# 3. VA PTSD-Repository Study-Clustered (CR1 by ptsdpubs_id) & arm_n Weighted
# ---------------------------------------------------------------------------
def cr1_cluster_wls(df: pd.DataFrame, y_col: str, x_cols: list[str], cluster_col: str, weight_col: str | None = None) -> dict:
    """Liang-Zeger CR1 cluster-robust OLS/WLS with small-sample G/(G-1) * (N-1)/(N-K) correction and df = G-1."""
    cols_needed = [y_col, cluster_col] + x_cols + ([weight_col] if weight_col else [])
    sub = df[cols_needed].dropna().copy()
    if weight_col:
        sub = sub[sub[weight_col] > 0].copy()

    y = sub[y_col].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(sub))] + [sub[c].to_numpy(dtype=float) for c in x_cols])
    names = ["Intercept"] + x_cols
    n, k = X.shape
    w = sub[weight_col].to_numpy(dtype=float) if weight_col else np.ones(n, dtype=float)
    w = w / np.mean(w)

    XtWX = (X.T * w) @ X
    XtWy = (X.T * w) @ y
    A_inv = np.linalg.pinv(XtWX)
    beta = A_inv @ XtWy
    resid = y - X @ beta

    clusters = sub[cluster_col].astype(str).to_numpy()
    uniq_g = np.unique(clusters)
    G = len(uniq_g)
    meat = np.zeros((k, k), dtype=float)
    for g in uniq_g:
        idx = clusters == g
        u_g = np.sum(X[idx] * (w[idx] * resid[idx])[:, None], axis=0)
        meat += np.outer(u_g, u_g)

    # CR1 finite-sample adjustment
    scale = (G / max(G - 1.0, 1.0)) * ((n - 1.0) / max(n - k, 1.0))
    cov = scale * (A_inv @ meat @ A_inv)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-30))
    t_stats = beta / se
    df_clust = G - 1
    t_crit = t_crit_95(df_clust)

    terms = {}
    for i, nm in enumerate(names):
        b_i = float(beta[i])
        se_i = float(se[i])
        p_i = student_t_pvalue(float(t_stats[i]), df_clust)
        terms[nm] = {
            "beta": round(b_i, 4),
            "se_cr1": round(se_i, 4),
            "t": round(float(t_stats[i]), 4),
            "df_clusters": int(df_clust),
            "p_cr1": round(float(p_i), 6),
            "ci_low": round(b_i - t_crit * se_i, 4),
            "ci_high": round(b_i + t_crit * se_i, 4),
        }
    return {"n_arms": int(n), "n_studies_clusters": int(G), "df_clusters": int(df_clust), "terms": terms}


def run_va_clustered_sensitivity() -> dict:
    print("\n--- Step 1.3: Computing VA PTSD-Repository Study-Clustered (ptsdpubs_id) & arm_n-Weighted Sensitivity ---")
    arms = pd.read_csv(PROC / "va_ptsd_repository_arms_classified.csv")
    arms["is_pure_vet"] = arms["military_status"].astype(str).str.lower().isin(
        ["veteran", "military", "veteran and active duty", "active duty"]
    )
    focal_tiers = [
        "Verbal Trauma-Focused Psychotherapy",
        "Visuospatial / Somatic / Dual-Task",
        "Active Embodied / Physical / Skill-Based",
    ]
    out = {}
    for scope_key, mask in [
        ("military_veteran_incl_mixed", arms["is_military_veteran"] == True),
        ("veteran_military_only", arms["is_pure_vet"] == True),
    ]:
        sub = arms[mask & arms["modality_tier"].isin(focal_tiers)].copy()
        sub["is_visuospatial"] = (sub["modality_tier"] == "Visuospatial / Somatic / Dual-Task").astype(float)
        sub["is_embodied"] = (sub["modality_tier"] == "Active Embodied / Physical / Skill-Based").astype(float)

        # Sample-size-weighted mean completion per tier
        w_means = {}
        for tier in focal_tiers:
            tdf = sub[(sub["modality_tier"] == tier) & sub["completion_pct"].notna() & (sub["arm_n"] > 0)]
            wm = float(np.average(tdf["completion_pct"], weights=tdf["arm_n"])) if len(tdf) else None
            esdf = sub[(sub["modality_tier"] == tier) & sub["within_smd_mean"].notna() & (sub["arm_n"] > 0)]
            wes = float(np.average(esdf["within_smd_mean"], weights=esdf["arm_n"])) if len(esdf) else None
            w_means[tier] = {
                "n_arms_comp": int(len(tdf)),
                "total_n_comp": int(tdf["arm_n"].sum()),
                "arm_n_weighted_completion_pct": round(wm, 2) if wm is not None else None,
                "n_arms_es": int(len(esdf)),
                "arm_n_weighted_epc_d": round(wes, 3) if wes is not None else None,
            }

        res_scope = {
            "arm_n_weighted_tier_means": w_means,
            "completion_cr1_unweighted": cr1_cluster_wls(sub, "completion_pct", ["is_visuospatial", "is_embodied"], "ptsdpubs_id"),
            "completion_cr1_arm_n_weighted": cr1_cluster_wls(sub, "completion_pct", ["is_visuospatial", "is_embodied"], "ptsdpubs_id", weight_col="arm_n"),
            "epc_d_cr1_unweighted": cr1_cluster_wls(sub, "within_smd_mean", ["is_visuospatial", "is_embodied"], "ptsdpubs_id"),
            "epc_d_cr1_arm_n_weighted": cr1_cluster_wls(sub, "within_smd_mean", ["is_visuospatial", "is_embodied"], "ptsdpubs_id", weight_col="arm_n"),
        }
        out[scope_key] = res_scope

        cu = res_scope["completion_cr1_unweighted"]
        cw = res_scope["completion_cr1_arm_n_weighted"]
        print(f"  [{scope_key}]")
        print(
            f"    CR1 Unweighted (arms={cu['n_arms']}, studies={cu['n_studies_clusters']}): "
            f"Ref(VerbalTF)={cu['terms']['Intercept']['beta']:.2f}% | "
            f"Visuo={cu['terms']['is_visuospatial']['beta']:+.2f}pp (SE={cu['terms']['is_visuospatial']['se_cr1']:.2f}, p={cu['terms']['is_visuospatial']['p_cr1']:.4f}) | "
            f"Embod={cu['terms']['is_embodied']['beta']:+.2f}pp (SE={cu['terms']['is_embodied']['se_cr1']:.2f}, p={cu['terms']['is_embodied']['p_cr1']:.4f})"
        )
        print(
            f"    CR1 arm_n-Weighted (arms={cw['n_arms']}, studies={cw['n_studies_clusters']}): "
            f"Ref(VerbalTF)={cw['terms']['Intercept']['beta']:.2f}% | "
            f"Visuo={cw['terms']['is_visuospatial']['beta']:+.2f}pp (SE={cw['terms']['is_visuospatial']['se_cr1']:.2f}, p={cw['terms']['is_visuospatial']['p_cr1']:.4f}) | "
            f"Embod={cw['terms']['is_embodied']['beta']:+.2f}pp (SE={cw['terms']['is_embodied']['se_cr1']:.2f}, p={cw['terms']['is_embodied']['p_cr1']:.4f})"
        )
    return out


def main():
    figs_info = rasterize_figures_300dpi()
    nhanes_taylor = run_nhanes_taylor_sensitivity()
    va_clustered = run_va_clustered_sensitivity()

    summary = {
        "figures_300dpi": figs_info,
        "nhanes_nchs_taylor_sensitivity": nhanes_taylor,
        "va_ptsd_study_clustered_sensitivity": va_clustered,
    }
    out_path = PROC / "sensitivity_checks_summary.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[DONE] Wrote {out_path}")


if __name__ == "__main__":
    main()
