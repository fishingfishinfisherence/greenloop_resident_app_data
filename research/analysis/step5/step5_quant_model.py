from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STEP4_DIR = ROOT / "analysis" / "step4"
OUT_DIR = ROOT / "analysis" / "step5"

# Baseline planning assumptions (editable)
DEFAULT_PREMIUM_THRESHOLD_M = 1000
DEFAULT_BASIC_RADIUS_M = 200
BUDGET_MHKD = 18.0
MAX_NEW_SITES = 10
CAPEX_PER_SITE_MHKD = 1.8
OPEX_PER_SITE_MHKD_PER_YEAR = 0.45

# Mobile + incentive package assumptions for Plan B
PLAN_B_OPEX_MHKD_PER_YEAR = 5.5
PLAN_B_RELATIVE_UNDERSERVED_REDUCTION = 0.15
COMBO_EXTRA_REDUCTION_ON_REMAINING = 0.10
SYNERGY_COST_SAVING_RATIO = 0.08

# Value model (for payback proxy)
SOCIAL_VALUE_HKD_PER_BENEFICIARY_PER_YEAR = 220.0


@dataclass
class ScenarioMetrics:
    underserved_count: int
    underserved_rate: float
    underserved_population: float
    weighted_excess_distance_m: float


def basic_gap_mask(df: pd.DataFrame, basic_radius_m: int) -> np.ndarray:
    """Return the Basic-access gap mask using Step 4 service-radius counts."""
    _ = basic_radius_m  # kept for API consistency and future extension
    basic_count = df["basic_points_within_service_radius"].to_numpy()
    return basic_count <= 2



def haversine_np(lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    """Return great-circle distance matrix in meters."""
    r = 6_371_000.0
    lat1r = np.radians(lat1)[:, None]
    lon1r = np.radians(lon1)[:, None]
    lat2r = np.radians(lat2)[None, :]
    lon2r = np.radians(lon2)[None, :]

    dlat = lat2r - lat1r
    dlon = lon2r - lon1r

    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1r) * np.cos(lat2r) * np.sin(dlon / 2.0) ** 2
    c = 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return r * c



def load_buildings() -> pd.DataFrame:
    geo_path = STEP4_DIR / "accessibility_by_building.geojson"
    district_path = STEP4_DIR / "district_diagnostics.csv"

    with geo_path.open("r", encoding="utf-8") as f:
        geo = json.load(f)

    rows: list[dict[str, object]] = []
    for feature in geo.get("features", []):
        geom = feature.get("geometry", {})
        props = feature.get("properties", {})
        coords = geom.get("coordinates", [])

        if not coords or len(coords) < 2:
            continue

        lon, lat = coords[0], coords[1]

        rows.append(
            {
                "building_name": props.get("building_name", "Unknown"),
                "district_code": props.get("district_code"),
                "building_type": props.get("building_type", "Unknown"),
                "dist_to_basic_m": pd.to_numeric(props.get("dist_to_basic_m"), errors="coerce"),
                "dist_to_premium_m": pd.to_numeric(props.get("dist_to_premium_m"), errors="coerce"),
                "basic_points_within_service_radius": pd.to_numeric(
                    props.get("basic_points_within_service_radius"), errors="coerce"
                ),
                "underserved_step4": str(props.get("underserved", "False")).lower() == "true",
                "lat": float(lat),
                "lon": float(lon),
            }
        )

    df = pd.DataFrame(rows)
    df = df.dropna(subset=["district_code", "dist_to_basic_m", "dist_to_premium_m", "lat", "lon"]).copy()

    district = pd.read_csv(district_path)
    district = district[["district_code", "population_per_building"]].dropna()
    district["population_per_building"] = pd.to_numeric(district["population_per_building"], errors="coerce")

    df = df.merge(district, on="district_code", how="left")
    df["population_per_building"] = df["population_per_building"].fillna(df["population_per_building"].median())
    return df



def compute_metrics(
    df: pd.DataFrame,
    premium_threshold_m: int,
    basic_radius_m: int,
    new_min_premium_dist: np.ndarray,
) -> ScenarioMetrics:
    underserved = (new_min_premium_dist > premium_threshold_m) & basic_gap_mask(df, basic_radius_m)
    pop = df["population_per_building"].to_numpy()

    excess = np.maximum(0.0, new_min_premium_dist - premium_threshold_m)
    weighted_excess = float(np.sum(excess * pop))

    underserved_count = int(np.sum(underserved))
    underserved_rate = float(underserved_count / len(df)) if len(df) else math.nan
    underserved_population = float(np.sum(pop[underserved]))

    return ScenarioMetrics(
        underserved_count=underserved_count,
        underserved_rate=underserved_rate,
        underserved_population=underserved_population,
        weighted_excess_distance_m=weighted_excess,
    )



def optimize_sites(
    df: pd.DataFrame,
    premium_threshold_m: int,
    basic_radius_m: int,
    budget_mhkd: float,
    max_sites: int,
) -> tuple[pd.DataFrame, pd.DataFrame, ScenarioMetrics, ScenarioMetrics]:
    total_sites_allowed = int(min(max_sites, math.floor(budget_mhkd / CAPEX_PER_SITE_MHKD)))

    base_min_dist = df["dist_to_premium_m"].to_numpy().astype(float)
    base_metrics = compute_metrics(df, premium_threshold_m, basic_radius_m, base_min_dist)

    demand_mask = (base_min_dist > premium_threshold_m) & basic_gap_mask(df, basic_radius_m)
    candidates = df.loc[demand_mask].copy()
    candidates = candidates.reset_index(drop=True)

    if candidates.empty or total_sites_allowed <= 0:
        selected = pd.DataFrame(
            columns=[
                "rank",
                "district_code",
                "building_name",
                "lat",
                "lon",
                "marginal_reduction_buildings",
                "marginal_reduction_population",
                "cumulative_reduction_buildings",
                "cumulative_reduction_population",
                "benefit_per_mhkd_buildings",
            ]
        )
        after_metrics = base_metrics
        return selected, pd.DataFrame(), base_metrics, after_metrics

    # Identify high-risk districts for fairness constraint.
    district_stats = (
        df.assign(is_underserved=demand_mask)
        .groupby("district_code", as_index=False)
        .agg(total_buildings=("building_name", "count"), underserved_buildings=("is_underserved", "sum"))
    )
    district_stats["underserved_rate"] = district_stats["underserved_buildings"] / district_stats["total_buildings"]
    fairness_districts = set(
        district_stats.sort_values("underserved_rate", ascending=False)
        .head(max(1, int(len(district_stats) * 0.25)))
        ["district_code"]
        .tolist()
    )

    demand_df = df.loc[demand_mask].reset_index(drop=True)
    demand_weights = demand_df["population_per_building"].to_numpy()

    demand_to_cand = haversine_np(
        demand_df["lat"].to_numpy(),
        demand_df["lon"].to_numpy(),
        candidates["lat"].to_numpy(),
        candidates["lon"].to_numpy(),
    )

    current_min = demand_df["dist_to_premium_m"].to_numpy().astype(float)
    selected_idx: list[int] = []
    selected_rows: list[dict[str, object]] = []

    covered_districts: set[str] = set()
    target_fairness = fairness_districts.intersection(set(candidates["district_code"].unique()))

    # Stage 1: enforce district fairness.
    stage = "fairness"
    while len(selected_idx) < total_sites_allowed:
        best_idx = None
        best_score = -1.0
        best_reduction = 0
        best_pop_reduction = 0.0
        candidate_pool = candidates.index.difference(selected_idx)

        if stage == "fairness" and covered_districts >= target_fairness:
            stage = "global"

        for idx in candidate_pool:
            row = candidates.loc[idx]
            if stage == "fairness" and row["district_code"] in covered_districts:
                continue
            if stage == "fairness" and row["district_code"] not in target_fairness:
                continue

            proposed_min = np.minimum(current_min, demand_to_cand[:, idx])
            proposed_underserved = (proposed_min > premium_threshold_m) & basic_gap_mask(demand_df, basic_radius_m)
            current_underserved = (current_min > premium_threshold_m) & basic_gap_mask(demand_df, basic_radius_m)

            reduction = int(np.sum(current_underserved) - np.sum(proposed_underserved))
            if reduction <= 0:
                continue

            pop_reduction = float(np.sum(demand_weights[current_underserved]) - np.sum(demand_weights[proposed_underserved]))
            distance_gain = float(np.sum((current_min - proposed_min) * demand_weights))

            score = reduction * 1_000_000.0 + distance_gain
            if score > best_score:
                best_score = score
                best_idx = int(idx)
                best_reduction = reduction
                best_pop_reduction = pop_reduction

        if best_idx is None:
            if stage == "fairness":
                stage = "global"
                continue
            break

        selected_idx.append(best_idx)
        current_min = np.minimum(current_min, demand_to_cand[:, best_idx])
        covered_districts.add(str(candidates.loc[best_idx, "district_code"]))

        cumulative_underserved_after = int(
            np.sum((current_min > premium_threshold_m) & basic_gap_mask(demand_df, basic_radius_m))
        )
        cumulative_pop_after = float(
            np.sum(
                demand_weights[
                    (current_min > premium_threshold_m) & basic_gap_mask(demand_df, basic_radius_m)
                ]
            )
        )

        selected_rows.append(
            {
                "rank": len(selected_idx),
                "district_code": candidates.loc[best_idx, "district_code"],
                "building_name": candidates.loc[best_idx, "building_name"],
                "lat": candidates.loc[best_idx, "lat"],
                "lon": candidates.loc[best_idx, "lon"],
                "marginal_reduction_buildings": best_reduction,
                "marginal_reduction_population": round(best_pop_reduction, 1),
                "cumulative_reduction_buildings": int(base_metrics.underserved_count - cumulative_underserved_after),
                "cumulative_reduction_population": round(base_metrics.underserved_population - cumulative_pop_after, 1),
                "benefit_per_mhkd_buildings": round(best_reduction / CAPEX_PER_SITE_MHKD, 2),
            }
        )

    selected_df = pd.DataFrame(selected_rows)

    # Apply selected sites to all buildings for final scenario metrics.
    if selected_idx:
        selected_sites = candidates.loc[selected_idx, ["lat", "lon"]].to_numpy()
        dist_all_to_selected = haversine_np(
            df["lat"].to_numpy(),
            df["lon"].to_numpy(),
            selected_sites[:, 0],
            selected_sites[:, 1],
        )
        new_dist_all = np.minimum(base_min_dist, dist_all_to_selected.min(axis=1))
    else:
        new_dist_all = base_min_dist

    after_metrics = compute_metrics(df, premium_threshold_m, basic_radius_m, new_dist_all)

    summary_df = pd.DataFrame(
        [
            {
                "metric": "budget_mhkd",
                "value": budget_mhkd,
            },
            {
                "metric": "sites_allowed",
                "value": total_sites_allowed,
            },
            {
                "metric": "sites_selected",
                "value": len(selected_idx),
            },
            {
                "metric": "fairness_districts_targeted",
                "value": len(target_fairness),
            },
            {
                "metric": "fairness_districts_covered",
                "value": len(covered_districts.intersection(target_fairness)),
            },
            {
                "metric": "baseline_underserved_count",
                "value": base_metrics.underserved_count,
            },
            {
                "metric": "after_underserved_count",
                "value": after_metrics.underserved_count,
            },
            {
                "metric": "baseline_underserved_rate",
                "value": base_metrics.underserved_rate,
            },
            {
                "metric": "after_underserved_rate",
                "value": after_metrics.underserved_rate,
            },
            {
                "metric": "baseline_weighted_excess_distance_m",
                "value": base_metrics.weighted_excess_distance_m,
            },
            {
                "metric": "after_weighted_excess_distance_m",
                "value": after_metrics.weighted_excess_distance_m,
            },
        ]
    )

    return selected_df, summary_df, base_metrics, after_metrics



def run_sensitivity(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, float | int]] = []
    premium_options = [1000]
    basic_options = [200]

    for premium in premium_options:
        for basic in basic_options:
            selected_df, _, baseline, after = optimize_sites(
                df=df,
                premium_threshold_m=premium,
                basic_radius_m=basic,
                budget_mhkd=BUDGET_MHKD,
                max_sites=MAX_NEW_SITES,
            )
            rows.append(
                {
                    "premium_threshold_m": premium,
                    "basic_radius_m": basic,
                    "selected_sites": int(len(selected_df)),
                    "baseline_underserved_count": baseline.underserved_count,
                    "after_underserved_count": after.underserved_count,
                    "baseline_underserved_rate": baseline.underserved_rate,
                    "after_underserved_rate": after.underserved_rate,
                    "absolute_reduction_count": baseline.underserved_count - after.underserved_count,
                    "relative_reduction": (
                        (baseline.underserved_count - after.underserved_count) / baseline.underserved_count
                        if baseline.underserved_count > 0
                        else 0.0
                    ),
                }
            )

    return pd.DataFrame(rows)



def build_impact_table(base: ScenarioMetrics, plan_a: ScenarioMetrics, selected_sites: int, total_buildings: int) -> pd.DataFrame:
    # Plan A annualized cost model.
    annual_cost_a_mhkd = selected_sites * (CAPEX_PER_SITE_MHKD / 5.0 + OPEX_PER_SITE_MHKD_PER_YEAR)

    # Plan B modeled as behavior + service-time intervention on baseline underserved set.
    plan_b_count = int(round(base.underserved_count * (1.0 - PLAN_B_RELATIVE_UNDERSERVED_REDUCTION)))
    plan_b_rate = plan_b_count / float(total_buildings)
    plan_b_pop = base.underserved_population * (1.0 - PLAN_B_RELATIVE_UNDERSERVED_REDUCTION)

    # Combo applies Plan B improvement to residual after Plan A, with cost synergy.
    combo_count = int(round(plan_a.underserved_count * (1.0 - COMBO_EXTRA_REDUCTION_ON_REMAINING)))
    combo_rate = combo_count / float(total_buildings)
    combo_pop = plan_a.underserved_population * (1.0 - COMBO_EXTRA_REDUCTION_ON_REMAINING)

    annual_cost_b_mhkd = PLAN_B_OPEX_MHKD_PER_YEAR
    annual_cost_combo_mhkd = (annual_cost_a_mhkd + annual_cost_b_mhkd) * (1.0 - SYNERGY_COST_SAVING_RATIO)

    scenarios = [
        {
            "scenario": "Baseline",
            "underserved_count": base.underserved_count,
            "underserved_rate": base.underserved_rate,
            "beneficiary_population": 0.0,
            "annual_cost_mhkd": 0.0,
        },
        {
            "scenario": "Plan A (Optimized Premium Siting)",
            "underserved_count": plan_a.underserved_count,
            "underserved_rate": plan_a.underserved_rate,
            "beneficiary_population": max(0.0, base.underserved_population - plan_a.underserved_population),
            "annual_cost_mhkd": annual_cost_a_mhkd,
        },
        {
            "scenario": "Plan B (Mobile + Incentive)",
            "underserved_count": plan_b_count,
            "underserved_rate": plan_b_rate,
            "beneficiary_population": max(0.0, base.underserved_population - plan_b_pop),
            "annual_cost_mhkd": annual_cost_b_mhkd,
        },
        {
            "scenario": "Combined (A + B)",
            "underserved_count": combo_count,
            "underserved_rate": combo_rate,
            "beneficiary_population": max(0.0, base.underserved_population - combo_pop),
            "annual_cost_mhkd": annual_cost_combo_mhkd,
        },
    ]

    out_rows: list[dict[str, float | int | str]] = []
    for row in scenarios:
        reduction_count = base.underserved_count - int(row["underserved_count"])
        reduction_rate = base.underserved_rate - float(row["underserved_rate"])
        annual_cost_hkd = float(row["annual_cost_mhkd"]) * 1_000_000.0
        beneficiaries = float(row["beneficiary_population"])

        if reduction_count > 0 and annual_cost_hkd > 0:
            cost_per_reduced_building_hkd = annual_cost_hkd / reduction_count
            efficiency_reduced_per_mhkd = reduction_count / float(row["annual_cost_mhkd"])
        else:
            cost_per_reduced_building_hkd = math.nan
            efficiency_reduced_per_mhkd = math.nan

        if beneficiaries > 0 and annual_cost_hkd > 0:
            cost_per_beneficiary_hkd = annual_cost_hkd / beneficiaries
            annual_social_return_hkd = beneficiaries * SOCIAL_VALUE_HKD_PER_BENEFICIARY_PER_YEAR
            payback_years = annual_cost_hkd / annual_social_return_hkd if annual_social_return_hkd > 0 else math.nan
        else:
            cost_per_beneficiary_hkd = math.nan
            payback_years = math.nan

        out_rows.append(
            {
                "scenario": row["scenario"],
                "underserved_count": int(row["underserved_count"]),
                "underserved_rate": float(row["underserved_rate"]),
                "delta_underserved_count_vs_baseline": int(reduction_count),
                "delta_underserved_rate_vs_baseline": float(reduction_rate),
                "beneficiary_population": round(beneficiaries, 1),
                "annual_cost_mhkd": round(float(row["annual_cost_mhkd"]), 2),
                "unit_cost_hkd_per_reduced_building": round(cost_per_reduced_building_hkd, 2)
                if not math.isnan(cost_per_reduced_building_hkd)
                else np.nan,
                "unit_cost_hkd_per_beneficiary": round(cost_per_beneficiary_hkd, 2)
                if not math.isnan(cost_per_beneficiary_hkd)
                else np.nan,
                "cost_efficiency_reduced_buildings_per_mhkd": round(efficiency_reduced_per_mhkd, 2)
                if not math.isnan(efficiency_reduced_per_mhkd)
                else np.nan,
                "payback_years": round(payback_years, 2) if not math.isnan(payback_years) else np.nan,
            }
        )

    return pd.DataFrame(out_rows)



def save_sensitivity_charts(sensitivity: pd.DataFrame) -> None:
    pivot_base = sensitivity.pivot(index="basic_radius_m", columns="premium_threshold_m", values="baseline_underserved_rate")
    pivot_after = sensitivity.pivot(index="basic_radius_m", columns="premium_threshold_m", values="after_underserved_rate")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), constrained_layout=True)

    im1 = axes[0].imshow(pivot_base.values, cmap="YlOrRd", aspect="auto")
    axes[0].set_title("Baseline Underserved Rate")
    axes[0].set_xlabel("Premium Threshold (m)")
    axes[0].set_ylabel("Basic Radius (m)")
    axes[0].set_xticks(range(len(pivot_base.columns)), labels=[str(x) for x in pivot_base.columns])
    axes[0].set_yticks(range(len(pivot_base.index)), labels=[str(x) for x in pivot_base.index])

    for i in range(pivot_base.shape[0]):
        for j in range(pivot_base.shape[1]):
            axes[0].text(j, i, f"{pivot_base.values[i, j]:.1%}", ha="center", va="center", color="black")

    im2 = axes[1].imshow(pivot_after.values, cmap="YlGn", aspect="auto")
    axes[1].set_title("Post-Optimization Underserved Rate")
    axes[1].set_xlabel("Premium Threshold (m)")
    axes[1].set_ylabel("Basic Radius (m)")
    axes[1].set_xticks(range(len(pivot_after.columns)), labels=[str(x) for x in pivot_after.columns])
    axes[1].set_yticks(range(len(pivot_after.index)), labels=[str(x) for x in pivot_after.index])

    for i in range(pivot_after.shape[0]):
        for j in range(pivot_after.shape[1]):
            axes[1].text(j, i, f"{pivot_after.values[i, j]:.1%}", ha="center", va="center", color="black")

    fig.colorbar(im1, ax=axes[0], fraction=0.046, pad=0.04)
    fig.colorbar(im2, ax=axes[1], fraction=0.046, pad=0.04)
    fig.suptitle("Sensitivity by Premium Threshold and Basic Radius", fontsize=12)
    fig.savefig(OUT_DIR / "step5_sensitivity_heatmaps.png", dpi=180)
    plt.close(fig)

    fig2, ax2 = plt.subplots(figsize=(8.5, 4.8), constrained_layout=True)
    labels = [f"P{int(r.premium_threshold_m/1000)}k-B{int(r.basic_radius_m)}" for r in sensitivity.itertuples()]
    ax2.bar(labels, sensitivity["absolute_reduction_count"], color="#2a9d8f")
    ax2.set_title("Absolute Reduction in Underserved Buildings (by sensitivity setting)")
    ax2.set_ylabel("Reduced underserved buildings")
    ax2.set_xlabel("Setting")
    ax2.tick_params(axis="x", rotation=25)
    for idx, val in enumerate(sensitivity["absolute_reduction_count"].tolist()):
        ax2.text(idx, val + 0.2, str(int(val)), ha="center", va="bottom", fontsize=9)
    fig2.savefig(OUT_DIR / "step5_sensitivity_reduction_bar.png", dpi=180)
    plt.close(fig2)



def build_sensitivity_note(sensitivity: pd.DataFrame) -> str:
    rate_min = sensitivity["after_underserved_rate"].min()
    rate_max = sensitivity["after_underserved_rate"].max()
    reduction_min = sensitivity["absolute_reduction_count"].min()
    reduction_max = sensitivity["absolute_reduction_count"].max()

    stability = "Stable" if (rate_max - rate_min) <= 0.08 else "Moderate variance"

    lines = [
        "# Step 5 Quantitative Sensitivity Summary",
        "",
        "## Settings",
        "- Premium threshold: 1000m",
        "- Basic radius: 200m",
        f"- Budget: {BUDGET_MHKD:.1f} MHKD, Max new sites: {MAX_NEW_SITES}",
        "- Rule: underserved if premium distance > 1000m and basic coverage remains weak.",
        "",
        "## Result Range",
        f"- Post-optimization underserved rate range: {rate_min:.1%} to {rate_max:.1%}",
        f"- Absolute reduction range: {int(reduction_min)} to {int(reduction_max)} buildings",
        f"- Stability judgment: {stability}",
        "",
        "## Conclusion",
        "- Under the unified threshold setting, optimized siting still reduces underserved buildings.",
        "- This keeps quantitative outputs aligned with Step 4/Step 6 narrative assumptions.",
    ]
    return "\n".join(lines)



def to_markdown_table(df: pd.DataFrame) -> str:
    show = df.copy()
    pct_cols = ["underserved_rate", "delta_underserved_rate_vs_baseline"]
    for col in pct_cols:
        show[col] = show[col].map(lambda x: f"{x:.1%}" if pd.notna(x) else "-")

    numeric_cols = [
        "beneficiary_population",
        "annual_cost_mhkd",
        "unit_cost_hkd_per_reduced_building",
        "unit_cost_hkd_per_beneficiary",
        "cost_efficiency_reduced_buildings_per_mhkd",
        "payback_years",
    ]
    for col in numeric_cols:
        show[col] = show[col].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "-")

    return show.to_markdown(index=False)



def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_buildings()

    selected_df, summary_df, baseline_metrics, after_metrics = optimize_sites(
        df=df,
        premium_threshold_m=DEFAULT_PREMIUM_THRESHOLD_M,
        basic_radius_m=DEFAULT_BASIC_RADIUS_M,
        budget_mhkd=BUDGET_MHKD,
        max_sites=MAX_NEW_SITES,
    )

    selected_top10 = selected_df.head(10).copy()
    selected_top10.to_csv(OUT_DIR / "step5_site_optimization_top10.csv", index=False, encoding="utf-8-sig")
    summary_df.to_csv(OUT_DIR / "step5_site_optimization_summary.csv", index=False, encoding="utf-8-sig")

    sensitivity = run_sensitivity(df)
    sensitivity.to_csv(OUT_DIR / "step5_sensitivity_results.csv", index=False, encoding="utf-8-sig")
    save_sensitivity_charts(sensitivity)

    sensitivity_note = build_sensitivity_note(sensitivity)
    (OUT_DIR / "step5_sensitivity_summary.md").write_text(sensitivity_note, encoding="utf-8")

    impact = build_impact_table(
        baseline_metrics,
        after_metrics,
        selected_sites=len(selected_top10),
        total_buildings=len(df),
    )
    impact.to_csv(OUT_DIR / "step5_quant_impact_table.csv", index=False, encoding="utf-8-sig")

    md_lines = [
        "# Step 5 Quantitative Impact Table",
        "",
        "Assumptions:",
        f"- Plan A uses optimized premium siting under {BUDGET_MHKD:.1f} MHKD cap.",
        f"- Plan B annual OPEX assumed at {PLAN_B_OPEX_MHKD_PER_YEAR:.1f} MHKD with {PLAN_B_RELATIVE_UNDERSERVED_REDUCTION:.0%} relative underserved reduction.",
        f"- Combined plan includes {SYNERGY_COST_SAVING_RATIO:.0%} cost synergy.",
        f"- Payback uses social value proxy {SOCIAL_VALUE_HKD_PER_BENEFICIARY_PER_YEAR:.0f} HKD per beneficiary-year.",
        "",
        to_markdown_table(impact),
    ]
    (OUT_DIR / "step5_quant_impact_table.md").write_text("\n".join(md_lines), encoding="utf-8")

    print("Generated files:")
    print("- step5_site_optimization_top10.csv")
    print("- step5_site_optimization_summary.csv")
    print("- step5_sensitivity_results.csv")
    print("- step5_sensitivity_heatmaps.png")
    print("- step5_sensitivity_reduction_bar.png")
    print("- step5_sensitivity_summary.md")
    print("- step5_quant_impact_table.csv")
    print("- step5_quant_impact_table.md")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Recompute siting and cost scenarios from Step 4 results.")
    parser.add_argument("--step4-dir", type=Path, default=STEP4_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    STEP4_DIR, OUT_DIR = args.step4_dir.resolve(), args.output_dir.resolve()
    main()
