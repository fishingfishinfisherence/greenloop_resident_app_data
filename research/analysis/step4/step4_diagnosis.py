from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parents[1]
DATA_DIR = ROOT_DIR / "clean_data"
QUALITY_DIR = DATA_DIR / "quality"
OUT_DIR = ROOT_DIR / "analysis" / "step4"

WGS84 = "EPSG:4326"
HK1980_GRID = "EPSG:2326"

BASIC_RADIUS_M = 200
PREMIUM_RADIUS_M = 1000
PREMIUM_GAP_THRESHOLD_M = 1000
BASIC_MIN_POINTS_THRESHOLD = 2
GRID_SIZE_M = 1000

DISTRICT_NAME_TO_CODE = {
    "CENTRAL AND WESTERN": "A",
    "WAN CHAI": "B",
    "EASTERN": "C",
    "SOUTHERN": "D",
    "YAU TSIM MONG": "E",
    "SHAM SHUI PO": "F",
    "KOWLOON CITY": "G",
    "WONG TAI SIN": "H",
    "KWUN TONG": "J",
    "KWAI TSING": "K",
    "TSUEN WAN": "L",
    "TUEN MUN": "M",
    "YUEN LONG": "N",
    "NORTH": "P",
    "TAI PO": "Q",
    "SHA TIN": "R",
    "SAI KUNG": "S",
    "ISLANDS": "T",
}

DISTRICT_CODE_TO_NAME = {v: k.title() for k, v in DISTRICT_NAME_TO_CODE.items()}


def first_existing(paths: list[Path]) -> Path:
    for p in paths:
        if p.exists():
            return p
    raise FileNotFoundError(f"No existing file found in candidates: {[str(p) for p in paths]}")


def ensure_out_dir() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)


def infer_dc_from_address(address: str) -> str | None:
    """Enhanced district code inference with multiple matching strategies."""
    if pd.isna(address):
        return None
    text = str(address).upper()

    # Strategy 1: Direct match with full district name
    for name, code in DISTRICT_NAME_TO_CODE.items():
        if name in text:
            return code

    # Strategy 2: Match with common abbreviations and variations
    district_patterns = {
        "A": ["CENTRAL", "ADMIRALTY", "MID-LEVELS"],
        "B": ["WAN CHAI", "CAUSEWAY BAY", "HAPPY VALLEY"],
        "C": ["EASTERN", "QUARRY BAY", "NORTH POINT", "SHAU KEI WAN", "CHAI WAN"],
        "D": ["SOUTHERN", "STANLEY", "ABERDEEN", "WONG CHUK HANG", "APO LEI CHAU", "WAH FU"],
        "E": ["YAU TSIM MONG", "TSIM SHA TSUI", "MONG KOK", "JORDAN", "YAU MA TEI"],
        "F": ["SHAM SHUI PO", "LAI CHI KOK", "CHEUNG SHA WAN", "MEI FOO"],
        "G": ["KOWLOON CITY", "HUNG HOM", "HO MAN TIN", "TO KWA WAN"],
        "H": ["WONG TAI SIN", "DIAMOND HILL", "SAN PO KONG", "LAI YIU"],
        "J": ["KWUN TONG", "YAU TONG", "LEI YUE MUN"],
        "K": ["KWAI TSING", "KWAI CHUNG", "TSING YI", "LAI KING"],
        "L": ["TSUEN WAN", "MA ON SHAN", "SHATIN"],
        "M": ["TUEN MUN", "TING KOK", "SIU LING", "TAK MING"],
        "N": ["YUEN LONG", "TIN SHUI WAI", "KAM TIN", "PING SHAN"],
        "P": ["NORTH", "FANLING", "SHEUNG SHUI"],  # Note: TAI PO maps to Q, but Northern District is P
        "Q": ["TAI PO", "TAI WAI"],  # TAI PO properly maps to Q
        "R": ["SHA TIN", "MA ON SHAN", "SHEK MUN", "FO TAN"],
        "S": ["SAI KUNG", "TIU KENG LENG", "CLEARWATER BAY", "HANG HAU"],
        "T": ["ISLANDS", "LANTAU", "CHEUNG CHAU", "PENG CHAU", "LAMMA"],
    }

    # Check patterns for each district code
    for code, patterns in district_patterns.items():
        for pattern in patterns:
            if isinstance(pattern, list):
                # Handle list of patterns
                for p in pattern:
                    if p in text:
                        return code
            else:
                if pattern in text:
                    return code

    # Strategy 3: Fallback - try to infer from region keywords
    region_mapping = {
        "HONG KONG": ["A", "B", "C", "D"],
        "KOWLOON": ["E", "F", "G", "H", "J"],
        "NEW TERRITORIES": ["K", "L", "M", "N", "P", "Q", "R", "S", "T"],
    }

    for region, codes in region_mapping.items():
        if region in text:
            # Return first code as fallback (not ideal but better than None)
            return codes[0]

    return None


def nearest_distance(buildings_m: gpd.GeoDataFrame, points_m: gpd.GeoDataFrame, col: str) -> pd.Series:
    if points_m.empty:
        return pd.Series(np.nan, index=buildings_m.index)
    joined = gpd.sjoin_nearest(
        buildings_m[["geometry"]],
        points_m[["geometry"]],
        how="left",
        distance_col=col,
    )
    return joined[col].groupby(level=0).min().reindex(buildings_m.index)


def count_points_within_radius(
    buildings_m: gpd.GeoDataFrame,
    points_m: gpd.GeoDataFrame,
    radius_m: int,
    out_col: str,
) -> pd.Series:
    if points_m.empty:
        return pd.Series(0, index=buildings_m.index)
    # Both inputs use the Hong Kong metric grid. Include points at the radius.
    joined = gpd.sjoin(buildings_m[["geometry"]], points_m[["geometry"]],
                       how="inner", predicate="dwithin", distance=radius_m)
    return joined.groupby(level=0).size().reindex(buildings_m.index, fill_value=0).rename(out_col)


def generate_data_quality_report(
    access_gdf: gpd.GeoDataFrame,
    clusters: pd.DataFrame,
    district_diag: pd.DataFrame,
    waste_overview: pd.DataFrame,
) -> Path:
    """Generate comprehensive data quality report."""
    report_lines = [
        "# Step 4 Data Quality Report",
        "",
        f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## 1. Building Accessibility Analysis",
        "",
        f"- Total buildings analyzed: {len(access_gdf)}",
        f"- Underserved buildings: {int(access_gdf['underserved'].sum())} ({access_gdf['underserved'].mean():.1%})",
        f"- Buildings with missing district_code: {access_gdf['district_code'].isna().sum()}",
        "",
        "### Building Type Distribution",
        "",
    ]

    for btype in access_gdf["building_type"].unique():
        subset = access_gdf[access_gdf["building_type"] == btype]
        report_lines.extend([
            f"- {btype}: {len(subset)} buildings, {int(subset['underserved'].sum())} underserved ({subset['underserved'].mean():.1%})",
        ])

    report_lines.extend([
        "",
        "## 2. District Code Quality",
        "",
        f"- Districts with missing code: {district_diag['district_code'].isna().sum()}",
    ])

    null_districts = district_diag[district_diag["district_code"].isna()]
    if not null_districts.empty:
        report_lines.extend([
            "- Records with missing district_code:",
            f"  - Total buildings: {null_districts['total_buildings'].sum()}",
            "",
        ])

    report_lines.extend([
        "",
        "## 3. Waste Trend Analysis",
        "",
        f"- Focus category: {waste_overview.iloc[0]['focus_waste_category']}",
        f"- Time range: {int(waste_overview.iloc[0]['start_year'])}-{int(waste_overview.iloc[0]['end_year'])}",
        f"- Recovery rate change: {100 * waste_overview.iloc[0]['recovery_rate_change']:+.1f} percentage points",
        "",
    ])

    report_lines.extend([
        "",
        "## 4. Clustering Analysis",
        "",
        f"- Total clusters found: {len(clusters)}",
        f"- Minimum cluster size: {clusters['underserved_building_count'].min() if not clusters.empty else 'N/A'}",
        f"- Maximum cluster size: {clusters['underserved_building_count'].max() if not clusters.empty else 'N/A'}",
        f"- Average private building share in clusters: {clusters['private_share'].mean():.1%}" if not clusters.empty else "- No clusters found",
        "",
        "## 5. Data Issues and Warnings",
        "",
    ])

    missing_summary_path = QUALITY_DIR / "waste_missingness_by_source.csv"
    missing_detail_path = QUALITY_DIR / "waste_missingness_by_source_year_category.csv"
    missing_rows = 0
    if missing_summary_path.exists():
        ms = pd.read_csv(missing_summary_path)
        if not ms.empty:
            missing_rows = int(pd.to_numeric(ms["row_count"], errors="coerce").fillna(0).sum())
            report_lines.extend([
                "## 5.1 Waste Source Missingness (kept for error statistics)",
                f"- Missing generation records with disposal/recovery present: {missing_rows}",
                f"- Source summary file: `{missing_summary_path.relative_to(ROOT_DIR)}`",
                f"- Source-year-category detail file: `{missing_detail_path.relative_to(ROOT_DIR)}`",
                "- Handling policy: ignore missing generation in ratio computation, keep explicit missingness audit files.",
                "",
            ])

    issues_found = []

    if access_gdf["district_code"].isna().sum() > 0:
        issues_found.append(f"⚠️ {access_gdf['district_code'].isna().sum()} buildings have missing district_code")

    if district_diag["population"].isna().sum() > 0:
        issues_found.append(f"⚠️ {district_diag['population'].isna().sum()} districts have missing population data")

    if clusters.empty:
        issues_found.append("⚠️ No underserved clusters found (may indicate underserved definition is too strict)")

    if waste_overview.iloc[0]["recovery_rate_change"] < 0:
        issues_found.append(f"⚠️ Recovery rate is declining ({100 * waste_overview.iloc[0]['recovery_rate_change']:+.1f} percentage points)")

    if missing_rows > 0:
        issues_found.append(
            f"ℹ️ Waste source coverage gap retained for transparency: {missing_rows} rows missing generation_q."
        )

    if issues_found:
        report_lines.extend(issues_found)
    else:
        report_lines.append("✅ No major data quality issues detected")

    report_lines.extend([
        "",
        "## 6. Recommendations",
        "",
        "- Review buildings with missing district_code and update address matching logic",
        "- Consider adjusting underserved cluster threshold based on policy requirements",
        "- Validate waste trend data with official sources",
    ])

    report_path = OUT_DIR / "data_quality_report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    return report_path


def load_population_household_latest() -> pd.DataFrame:
    pop_path = first_existing(
        [
            DATA_DIR / "step2_ready" / "tabular" / "人口普查表_110-06811.csv",
            DATA_DIR / "step2_ready" / "tabular" / "census_table_110-06811.csv",
        ]
    )
    hh_path = first_existing(
        [
            DATA_DIR / "step2_ready" / "tabular" / "人口普查表_130-06801.csv",
            DATA_DIR / "step2_ready" / "tabular" / "census_table_130-06801.csv",
        ]
    )

    pop = pd.read_csv(pop_path)
    hh = pd.read_csv(hh_path)

    pop["ccyy"] = pd.to_numeric(pop["ccyy"], errors="coerce")
    pop["obs_value"] = pd.to_numeric(pop["obs_value"], errors="coerce")
    pop_latest = int(pop["ccyy"].max())

    pop_d = pop[
        (pop["ccyy"] == pop_latest)
        & pop["dc"].notna()
        & (pop["dc"].astype(str).str.strip() != "")
        & (pop["sex"].isna() | (pop["sex"].astype(str).str.strip() == ""))
        & (pop["age"].isna() | (pop["age"].astype(str).str.strip() == ""))
    ][["dc", "obs_value"]].rename(columns={"obs_value": "population_k"})

    hh["ccyy"] = pd.to_numeric(hh["ccyy"], errors="coerce")
    hh["obs_value"] = pd.to_numeric(hh["obs_value"], errors="coerce")
    hh_latest = int(hh["ccyy"].max())

    hh_d = hh[
        (hh["ccyy"] == hh_latest)
        & hh["dc"].notna()
        & (hh["dc"].astype(str).str.strip() != "")
        & (hh["hhsize"].isna() | (hh["hhsize"].astype(str).str.strip() == ""))
    ][["dc", "obs_value"]].rename(columns={"obs_value": "households_k"})

    out = pop_d.merge(hh_d, on="dc", how="outer")
    out["population"] = out["population_k"] * 1000
    out["households"] = out["households_k"] * 1000
    out["avg_household_size_from_tables"] = out["population"] / out["households"]
    out["district_name"] = out["dc"].map(DISTRICT_CODE_TO_NAME)
    out["census_year"] = max(pop_latest, hh_latest)
    return out


def build_accessibility_outputs() -> tuple[pd.DataFrame, gpd.GeoDataFrame, pd.DataFrame]:
    points_path = first_existing(
        [
            DATA_DIR / "清洗_回收站与可回收收集点.geojson",
            DATA_DIR / "clean_points.geojson",
        ]
    )
    buildings_path = first_existing(
        [
            DATA_DIR / "清洗_建筑与住房点位_私人公屋居屋.geojson",
            DATA_DIR / "clean_buildings.geojson",
        ]
    )

    points = gpd.read_file(points_path).to_crs(WGS84)
    buildings = gpd.read_file(buildings_path).to_crs(WGS84)

    buildings["district_name_raw"] = buildings["district"].astype(str)
    buildings["district_name_norm"] = buildings["district_name_raw"].str.upper().str.strip()
    private_mask = buildings["building_type"].eq("Private")
    buildings.loc[private_mask, "district_code"] = buildings.loc[private_mask, "address"].apply(infer_dc_from_address)
    buildings.loc[~private_mask, "district_code"] = buildings.loc[~private_mask, "district_name_norm"].map(DISTRICT_NAME_TO_CODE)

    # Fallback inference for any unresolved district_code records.
    unresolved = buildings["district_code"].isna() | (buildings["district_code"].astype(str).str.strip() == "")
    buildings.loc[unresolved, "district_code"] = buildings.loc[unresolved, "address"].apply(infer_dc_from_address)

    unresolved = buildings["district_code"].isna() | (buildings["district_code"].astype(str).str.strip() == "")
    buildings.loc[unresolved, "district_code"] = buildings.loc[unresolved, "building_name"].apply(infer_dc_from_address)

    buildings_m = buildings.to_crs(HK1980_GRID)
    points_m = points.to_crs(HK1980_GRID)

    basic_m = points_m[points_m["access_level"] == "Basic Access"].copy()
    premium_m = points_m[points_m["access_level"] == "Premium Access"].copy()

    buildings_m["dist_to_basic_m"] = nearest_distance(buildings_m, basic_m, "dist_to_basic_m")
    buildings_m["dist_to_premium_m"] = nearest_distance(buildings_m, premium_m, "dist_to_premium_m")

    buildings_m["basic_points_within_service_radius"] = count_points_within_radius(
        buildings_m, basic_m, BASIC_RADIUS_M, "basic_points_within_service_radius"
    )
    buildings_m["premium_points_within_service_radius"] = count_points_within_radius(
        buildings_m, premium_m, PREMIUM_RADIUS_M, "premium_points_within_service_radius"
    )

    # Underserved means outside premium service range and with weak nearby basic coverage.
    buildings_m["underserved"] = (
        (buildings_m["dist_to_premium_m"] > PREMIUM_GAP_THRESHOLD_M)
        & (buildings_m["basic_points_within_service_radius"] <= BASIC_MIN_POINTS_THRESHOLD)
    )

    buildings_wgs = buildings_m.to_crs(WGS84)

    keep_cols = [
        "building_name",
        "address",
        "district_code",
        "building_type",
        "dist_to_basic_m",
        "dist_to_premium_m",
        "basic_points_within_service_radius",
        "premium_points_within_service_radius",
        "underserved",
        "geometry",
    ]
    access_gdf = buildings_wgs[keep_cols].copy()

    underserved = buildings_m[buildings_m["underserved"]].copy()
    underserved["grid_x"] = (underserved.geometry.x // GRID_SIZE_M).astype(int)
    underserved["grid_y"] = (underserved.geometry.y // GRID_SIZE_M).astype(int)

    cluster = (
        underserved.groupby(["grid_x", "grid_y"], dropna=False)
        .agg(
            underserved_building_count=("building_name", "count"),
            private_count=("building_type", lambda s: (s == "Private").sum()),
            prh_count=("building_type", lambda s: (s == "PRH").sum()),
            hos_count=("building_type", lambda s: (s == "HOS").sum()),
            avg_dist_basic_m=("dist_to_basic_m", "mean"),
            avg_dist_premium_m=("dist_to_premium_m", "mean"),
            centroid_x=("geometry", lambda g: g.x.mean()),
            centroid_y=("geometry", lambda g: g.y.mean()),
        )
        .reset_index()
        .sort_values("underserved_building_count", ascending=False)
    )

    cluster["private_share"] = cluster["private_count"] / cluster["underserved_building_count"]
    cluster = cluster[cluster["underserved_building_count"] >= 5].copy()

    if not cluster.empty:
        cluster_gdf = gpd.GeoDataFrame(
            cluster,
            geometry=gpd.points_from_xy(cluster["centroid_x"], cluster["centroid_y"]),
            crs=HK1980_GRID,
        ).to_crs(WGS84)
        cluster["cluster_lon"] = cluster_gdf.geometry.x
        cluster["cluster_lat"] = cluster_gdf.geometry.y
    else:
        cluster["cluster_lon"] = []
        cluster["cluster_lat"] = []

    district_summary = (
        access_gdf.groupby(["district_code", "building_type"], dropna=False)
        .agg(
            building_count=("building_name", "count"),
            underserved_count=("underserved", "sum"),
            underserved_rate=("underserved", "mean"),
            avg_dist_to_basic_m=("dist_to_basic_m", "mean"),
            avg_dist_to_premium_m=("dist_to_premium_m", "mean"),
        )
        .reset_index()
    )

    return district_summary, access_gdf, cluster


def build_district_diagnostics(district_summary: pd.DataFrame) -> pd.DataFrame:
    census = load_population_household_latest()

    district_summary = district_summary.copy()
    district_summary["basic_weighted_component"] = (
        district_summary["avg_dist_to_basic_m"] * district_summary["building_count"]
    )
    district_summary["premium_weighted_component"] = (
        district_summary["avg_dist_to_premium_m"] * district_summary["building_count"]
    )

    district_totals = (
        district_summary.groupby("district_code", dropna=False)
        .agg(
            total_buildings=("building_count", "sum"),
            underserved_buildings=("underserved_count", "sum"),
            basic_weighted_component=("basic_weighted_component", "sum"),
            premium_weighted_component=("premium_weighted_component", "sum"),
        )
        .reset_index()
    )
    district_totals["weighted_basic_distance_m"] = (
        district_totals["basic_weighted_component"] / district_totals["total_buildings"]
    )
    district_totals["weighted_premium_distance_m"] = (
        district_totals["premium_weighted_component"] / district_totals["total_buildings"]
    )
    district_totals = district_totals.drop(columns=["basic_weighted_component", "premium_weighted_component"])
    district_totals["underserved_rate"] = (
        district_totals["underserved_buildings"] / district_totals["total_buildings"]
    )

    out = district_totals.merge(census, left_on="district_code", right_on="dc", how="left")
    out["population_per_building"] = out["population"] / out["total_buildings"]
    out["underserved_per_10k_pop"] = out["underserved_buildings"] / out["population"] * 10000
    out["district_name"] = out["district_code"].map(DISTRICT_CODE_TO_NAME)

    out = out.sort_values(["underserved_rate", "population_per_building"], ascending=False)
    return out


def build_waste_trend() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build waste trend analysis with enhanced robustness."""
    waste_path = first_existing(
        [
            DATA_DIR / "清洗_固体废物时序.csv",
            DATA_DIR / "clean_waste_timeseries.csv",
        ]
    )
    waste = pd.read_csv(waste_path)

    waste["year"] = pd.to_numeric(waste["year"], errors="coerce")
    for col in ["generation_q", "disposal_q", "recovery_q", "recovery_rate"]:
        waste[col] = pd.to_numeric(waste[col], errors="coerce")

    cat_summary = (
        waste.groupby("waste_cat_sc", dropna=False)
        .agg(
            years=("year", "nunique"),
            total_generation=("generation_q", "sum"),
            total_recovery=("recovery_q", "sum"),
            total_disposal=("disposal_q", "sum"),
        )
        .reset_index()
        .sort_values("total_generation", ascending=False)
    )

    # Enhanced: Check if we have valid data
    if cat_summary.empty:
        raise ValueError("cat_summary is empty - no waste data available")

    valid_categories = cat_summary[cat_summary["total_generation"] > 0]
    if valid_categories.empty:
        # Fallback: use category with most years of data
        target_cat = cat_summary.sort_values("years", ascending=False).iloc[0]["waste_cat_sc"]
    else:
        target_cat = valid_categories.iloc[0]["waste_cat_sc"]

    trend = waste[waste["waste_cat_sc"] == target_cat].sort_values("year").copy()
    trend = trend.dropna(subset=["generation_q", "disposal_q", "recovery_q"])

    if not trend.empty and trend["recovery_rate"].notna().sum() >= 2:
        rr = trend.dropna(subset=["recovery_rate"])
        slope = np.polyfit(rr["year"], rr["recovery_rate"], 1)[0]
        change = rr["recovery_rate"].iloc[-1] - rr["recovery_rate"].iloc[0]
    else:
        slope = np.nan
        change = np.nan

    overview = pd.DataFrame(
        [
            {
                "focus_waste_category": target_cat,
                "start_year": int(trend["year"].min()) if not trend.empty else np.nan,
                "end_year": int(trend["year"].max()) if not trend.empty else np.nan,
                "generation_start": trend["generation_q"].iloc[0] if not trend.empty else np.nan,
                "generation_end": trend["generation_q"].iloc[-1] if not trend.empty else np.nan,
                "disposal_start": trend["disposal_q"].iloc[0] if not trend.empty else np.nan,
                "disposal_end": trend["disposal_q"].iloc[-1] if not trend.empty else np.nan,
                "recovery_rate_start": trend["recovery_rate"].iloc[0] if not trend.empty else np.nan,
                "recovery_rate_end": trend["recovery_rate"].iloc[-1] if not trend.empty else np.nan,
                "recovery_rate_change": change,
                "recovery_rate_slope_per_year": slope,
            }
        ]
    )

    return trend, overview


def write_evidence_sentences(
    access_gdf: gpd.GeoDataFrame,
    clusters: pd.DataFrame,
    district_diag: pd.DataFrame,
    waste_overview: pd.DataFrame,
) -> Path:
    total_b = len(access_gdf)
    underserved_b = int(access_gdf["underserved"].sum())
    underserved_rate = underserved_b / total_b if total_b else np.nan

    type_stats = (
        access_gdf.groupby("building_type", dropna=False)["underserved"]
        .mean()
        .sort_values(ascending=False)
    )

    top_cluster = clusters.sort_values("underserved_building_count", ascending=False).head(1)
    top_district = district_diag.dropna(subset=["district_code"]).head(1)

    w = waste_overview.iloc[0]

    s1 = (
        f"可达性证据：在 {total_b} 个建筑点中，有 {underserved_b} 个被判定为欠服务，"
        f"占比 {underserved_rate:.1%}；其中欠服务率最高的建筑类型为 {type_stats.index[0]}"
        f"（{type_stats.iloc[0]:.1%}）。"
    )

    if not top_cluster.empty:
        c = top_cluster.iloc[0]
        s2 = (
            f"空间聚类证据：最大欠服务聚类包含 {int(c['underserved_building_count'])} 个建筑，"
            f"平均到最近 Basic/Premium 设施距离分别约 {c['avg_dist_basic_m']:.0f}m / {c['avg_dist_premium_m']:.0f}m，"
            f"私楼占比 {c['private_share']:.1%}。"
        )
    else:
        d = top_district.iloc[0]
        s2 = (
            f"区级叠加证据：{d['district_name']} 欠服务率最高（{d['underserved_rate']:.1%}），"
            f"且每栋建筑承载人口压力约 {d['population_per_building']:.0f} 人/栋。"
        )

    s3 = (
        f"历史趋势证据：在 {w['focus_waste_category']} 类别中，{int(w['start_year'])}-{int(w['end_year'])} 年回收率"
        f"由 {w['recovery_rate_start']:.1%} 变为 {w['recovery_rate_end']:.1%}（变化 {100 * w['recovery_rate_change']:+.1f} 个百分点），"
        f"该变化描述全港年度趋势，设施部署的影响需另行估计。"
    )

    out = OUT_DIR / "step4_evidence_sentences.md"
    out.write_text("\n".join(["# Step 4 Evidence Sentences", "", f"1. {s1}", f"2. {s2}", f"3. {s3}"]), encoding="utf-8")
    return out


def main() -> None:
    ensure_out_dir()

    district_summary, access_gdf, clusters = build_accessibility_outputs()
    district_diag = build_district_diagnostics(district_summary)
    waste_trend, waste_overview = build_waste_trend()

    access_gdf.to_file(OUT_DIR / "accessibility_by_building.geojson", driver="GeoJSON")
    access_gdf.drop(columns="geometry").to_csv(OUT_DIR / "accessibility_by_building.csv", index=False, encoding="utf-8-sig")

    clusters.to_csv(OUT_DIR / "underserved_clusters.csv", index=False, encoding="utf-8-sig")
    district_summary.to_csv(OUT_DIR / "district_access_by_type.csv", index=False, encoding="utf-8-sig")
    district_diag.to_csv(OUT_DIR / "district_diagnostics.csv", index=False, encoding="utf-8-sig")

    waste_trend.to_csv(OUT_DIR / "waste_trend_focus_category.csv", index=False, encoding="utf-8-sig")
    waste_overview.to_csv(OUT_DIR / "waste_trend_summary.csv", index=False, encoding="utf-8-sig")

    evidence_path = write_evidence_sentences(access_gdf, clusters, district_diag, waste_overview)

    # Enhanced: Generate data quality report
    quality_report_path = generate_data_quality_report(access_gdf, clusters, district_diag, waste_overview)

    print("Step 4 outputs created at:", OUT_DIR)
    print("Key files:")
    print(OUT_DIR / "accessibility_by_building.csv")
    print(OUT_DIR / "underserved_clusters.csv")
    print(OUT_DIR / "district_diagnostics.csv")
    print(OUT_DIR / "waste_trend_summary.csv")
    print(evidence_path)
    print(quality_report_path)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Recompute Green Loop building accessibility from the competition's cleaned inputs.")
    parser.add_argument("--project-dir", type=Path, default=ROOT_DIR, help="Directory containing clean_data/")
    parser.add_argument("--output-dir", type=Path, help="Directory for regenerated Step 4 results")
    args = parser.parse_args()
    ROOT_DIR = args.project_dir.resolve()
    DATA_DIR = ROOT_DIR / "clean_data"
    QUALITY_DIR = DATA_DIR / "quality"
    OUT_DIR = args.output_dir.resolve() if args.output_dir else ROOT_DIR / "analysis" / "step4"
    main()
