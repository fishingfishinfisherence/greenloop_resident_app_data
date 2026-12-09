"""
Green Loop Dashboard v5 — 重构版
4-Section story: 需求 → 诊断 → 三阶段方案 → 成本与效果
Apple-style light theme, single-page scroll
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
try:
    import geopandas as gpd
except Exception:
    gpd = None

try:
    import folium
    from folium.plugins import HeatMap, MarkerCluster
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except Exception:
    HAS_FOLIUM = False

# ══════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Green Loop — HK Recycling Gap",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════════
# CSS — Apple light theme, presentation-ready sizes
# ══════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: #1d1d1f !important;
}
.stApp { background: #ffffff !important; color: #1d1d1f !important; }

/* Sidebar */
[data-testid="stSidebar"] { background: #f5f5f7 !important; border-right: 1px solid #e5e5e7 !important; }
[data-testid="stSidebar"] * { color: #1d1d1f !important; }

/* ── Section headers ── */
.section-header {
    text-align: center;
    padding: 48px 0 8px;
}
.section-header h1 {
    font-size: 3.6rem !important;
    font-weight: 800 !important;
    color: #1d1d1f !important;
    letter-spacing: -0.03em !important;
    margin: 0 !important;
    line-height: 1.15 !important;
}
.section-header .subtitle {
    font-size: 1.6rem;
    color: #86868b;
    font-weight: 400;
    margin-top: 10px;
    line-height: 1.5;
}
.section-num {
    display: inline-block;
    background: #f5f5f7;
    color: #86868b;
    border-radius: 20px;
    padding: 6px 18px;
    font-size: 1.1rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 10px;
}

/* ── h4 subheadings ── */
h4, .stMarkdown h4 {
    font-size: 1.6rem !important;
    font-weight: 700 !important;
    color: #1d1d1f !important;
    margin-top: 16px !important;
}

/* ── Metric Cards ── */
div[data-testid="metric-container"] {
    background: #f5f5f7 !important;
    border: 1px solid #e5e5e7 !important;
    border-radius: 16px !important;
    padding: 20px 22px !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
}
div[data-testid="metric-container"] label {
    color: #6e6e73 !important;
    font-size: 1.1rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.06em !important;
    font-weight: 600 !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #1d1d1f !important;
    font-size: 2.8rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
}
div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    color: #6e6e73 !important;
    font-size: 1.05rem !important;
}

/* ── DataFrames ── */
[data-testid="stDataFrame"] { border-radius: 12px !important; overflow: hidden !important; }
[data-testid="stDataFrame"] table { font-size: 1.15rem !important; }
[data-testid="stDataFrame"] th { font-size: 1.15rem !important; font-weight: 700 !important; padding: 10px 14px !important; }
[data-testid="stDataFrame"] td { font-size: 1.15rem !important; padding: 8px 14px !important; }

/* ── Cards ── */
.apple-card {
    background: #f5f5f7; border: 1px solid #e5e5e7; border-radius: 16px;
    padding: 24px 28px; margin: 10px 0; font-size: 1.35rem; color: #1d1d1f; line-height: 1.7;
}
.apple-card b { color: #1d1d1f; }
.apple-card-green {
    background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 16px;
    padding: 24px 28px; margin: 10px 0; font-size: 1.35rem; color: #166534; line-height: 1.7;
}
.apple-card-amber {
    background: #fffbeb; border: 1px solid #fde68a; border-radius: 16px;
    padding: 24px 28px; margin: 10px 0; font-size: 1.35rem; color: #92400e; line-height: 1.7;
}
.apple-card-red {
    background: #fef2f2; border: 1px solid #fecaca; border-radius: 16px;
    padding: 24px 28px; margin: 10px 0; font-size: 1.35rem; color: #991b1b; line-height: 1.7;
}
.apple-card-blue {
    background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 16px;
    padding: 24px 28px; margin: 10px 0; font-size: 1.35rem; color: #1e40af; line-height: 1.7;
}
/* key numbers inside cards */
.big-num { font-size: 1.8rem; font-weight: 800; }

/* ── Map Legend ── */
.map-legend {
    display: flex; flex-wrap: wrap; gap: 16px 28px;
    padding: 14px 22px; margin: 8px 0 16px;
    background: #f5f5f7; border: 1px solid #e5e5e7; border-radius: 12px;
    font-size: 1.15rem; color: #1d1d1f;
}
.legend-dot {
    display: inline-block; width: 14px; height: 14px; border-radius: 50%;
    margin-right: 6px; vertical-align: middle;
}
.legend-line {
    display: inline-block; width: 20px; height: 4px; border-radius: 2px;
    margin-right: 6px; vertical-align: middle;
}

/* ── Dividers ── */
.section-divider { border: none; border-top: 1px solid #e5e5e7; margin: 48px 0; }

/* ── Footer ── */
.footer { text-align: center; color: #86868b; font-size: 1.2rem; padding: 30px 0; border-top: 1px solid #e5e5e7; margin-top: 48px; }

/* ── Global text ── */
p, span, div, label { color: #1d1d1f; font-size: 1.2rem; }
.stCaption, caption { color: #6e6e73 !important; font-size: 1.1rem !important; }

/* ── Timeline ── */
.timeline-item {
    background: #f5f5f7; border: 1px solid #e5e5e7; border-radius: 16px;
    padding: 22px 26px; margin: 8px 0; font-size: 1.3rem; line-height: 1.6;
}
.timeline-label {
    display: inline-block; border-radius: 20px; padding: 4px 14px;
    font-size: 1.05rem; font-weight: 600; letter-spacing: 0.04em; margin-bottom: 8px;
}

/* ── Image ── */
.img-caption {
    background: #f5f5f7; padding: 12px 16px; font-size: 1.1rem;
    color: #6e6e73; font-weight: 500; text-align: center;
}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════
# PATHS & CONSTANTS
# ══════════════════════════════════════════════════════════════════════
APP_DIR = Path(__file__).resolve().parent
PACKAGED = (APP_DIR / "data" / "step4").is_dir()
ROOT_DIR = APP_DIR if PACKAGED else APP_DIR.parents[1]
ANALYSIS_DIR = ROOT_DIR / ("data" if PACKAGED else "analysis")
STEP4_DIR = ANALYSIS_DIR / "step4"
STEP4B_DIR = ANALYSIS_DIR / "step4b"
STEP5_DIR = ANALYSIS_DIR / "step5"
CLEAN_DIR = (ANALYSIS_DIR if PACKAGED else ROOT_DIR) / "clean_data"
IMAGE_DIR = APP_DIR / "images" if PACKAGED else ROOT_DIR
IMG_STREET_STATION = IMAGE_DIR / "r_store_slideshow_009.webp"
IMG_MOBILE_TRUCK = IMAGE_DIR / "r_station_slideshow_004.webp"

GREEN_ACCENT = "#22c55e"
GREEN_DARK = "#166534"
RED_ACCENT = "#ef4444"
BLUE_ACCENT = "#3b82f6"
AMBER_ACCENT = "#f59e0b"
PURPLE_ACCENT = "#7a0177"

BASIC_RADIUS_M = 200
PREMIUM_RADIUS_M = 1000
PLOTLY_FONT = 15

PLOTLY_LAYOUT = dict(
    template="plotly_white",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, -apple-system, sans-serif", color="#1d1d1f", size=PLOTLY_FONT),
    title_font=dict(size=20, color="#1d1d1f"),
    xaxis=dict(gridcolor="#f0f0f0", linecolor="#e5e5e7"),
    yaxis=dict(gridcolor="#f0f0f0", linecolor="#e5e5e7"),
    margin=dict(t=50, b=40, l=50, r=20),
)

# ══════════════════════════════════════════════════════════════════════
# DATA LOADERS
# ══════════════════════════════════════════════════════════════════════
@st.cache_data
def load_all_data():
    d = {}
    d["trend"] = pd.read_csv(STEP4_DIR / "waste_trend_focus_category.csv")
    d["access"] = pd.read_csv(STEP4_DIR / "accessibility_by_building.csv")
    d["district"] = pd.read_csv(STEP4_DIR / "district_diagnostics.csv")
    d["clusters"] = pd.read_csv(STEP4_DIR / "underserved_clusters.csv")
    d["gap_ht"] = pd.read_csv(STEP4B_DIR / "gap_by_housing_type.csv")
    d["top10"] = pd.read_csv(STEP5_DIR / "step5_site_optimization_top10.csv")
    d["impact"] = pd.read_csv(STEP5_DIR / "step5_quant_impact_table.csv")
    d["fac_network"] = pd.read_csv(STEP4B_DIR / "facility_network_mapping.csv")
    d["smart_priority"] = pd.read_csv(STEP4B_DIR / "smart_bin_upgrade_priority.csv")
    d["net_summary"] = pd.read_csv(STEP4B_DIR / "network_summary_by_district.csv")
    # clean
    d["access"]["underserved"] = d["access"]["underserved"].astype(str).str.lower().eq("true")
    d["access"]["dist_to_premium_m"] = pd.to_numeric(d["access"]["dist_to_premium_m"], errors="coerce")
    d["access"]["dist_to_basic_m"] = pd.to_numeric(d["access"]["dist_to_basic_m"], errors="coerce")
    d["trend"]["year"] = pd.to_numeric(d["trend"]["year"], errors="coerce")
    d["trend"]["recovery_rate"] = pd.to_numeric(d["trend"]["recovery_rate"], errors="coerce")
    d["district"]["underserved_rate"] = pd.to_numeric(d["district"]["underserved_rate"], errors="coerce")
    return d

@st.cache_data
def load_geo_layers():
    if gpd is None:
        return pd.DataFrame(), pd.DataFrame()
    pts_path = CLEAN_DIR / "清洗_回收站与可回收收集点.geojson"
    bldg_path = STEP4_DIR / "accessibility_by_building.geojson"
    if not pts_path.exists() or not bldg_path.exists():
        return pd.DataFrame(), pd.DataFrame()
    pts_gdf = gpd.read_file(pts_path).to_crs("EPSG:4326")
    pts_df = pd.DataFrame(pts_gdf.drop(columns="geometry"))
    pts_df["lat"] = pts_gdf.geometry.y
    pts_df["lon"] = pts_gdf.geometry.x
    bldg_gdf = gpd.read_file(bldg_path).to_crs("EPSG:4326")
    bldg_df = pd.DataFrame(bldg_gdf.drop(columns="geometry"))
    bldg_df["lat"] = bldg_gdf.geometry.y
    bldg_df["lon"] = bldg_gdf.geometry.x
    bldg_df["underserved"] = bldg_df["underserved"].astype(str).str.lower().eq("true")
    bldg_df["dist_to_premium_m"] = pd.to_numeric(bldg_df["dist_to_premium_m"], errors="coerce")
    bldg_df["dist_to_basic_m"] = pd.to_numeric(bldg_df["dist_to_basic_m"], errors="coerce")
    return pts_df.dropna(subset=["lat", "lon"]), bldg_df.dropna(subset=["lat", "lon"])

# ══════════════════════════════════════════════════════════════════════
# MAP BUILDERS
# ══════════════════════════════════════════════════════════════════════
def build_coverage_gap_map(recycle_points, buildings_geo, district_diag, max_circles):
    """S2a: three-layer coverage gap map."""
    center_lat = float(buildings_geo["lat"].median())
    center_lon = float(buildings_geo["lon"].median())
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10.8,
                   tiles="CartoDB Positron", control_scale=True)

    rp = recycle_points.copy()
    rp["access_level"] = rp["access_level"].astype(str)
    basic = rp[rp["access_level"].str.contains("Basic", case=False, na=False)].copy()
    premium = rp[rp["access_level"].str.contains("Premium", case=False, na=False)].copy()
    if len(basic) > max_circles:
        basic = basic.sample(n=max_circles, random_state=42)
    if len(premium) > max_circles:
        premium = premium.sample(n=max_circles, random_state=42)

    fg_basic = folium.FeatureGroup(name=f"Basic Service Circles ({BASIC_RADIUS_M}m)", show=True)
    fg_premium = folium.FeatureGroup(name=f"Premium Service Circles ({PREMIUM_RADIUS_M}m)", show=True)
    for row in basic.itertuples(index=False):
        folium.Circle(location=[row.lat, row.lon], radius=BASIC_RADIUS_M,
                      color="#2b8cbe", fill=True, fill_opacity=0.05, weight=1).add_to(fg_basic)
    for row in premium.itertuples(index=False):
        folium.Circle(location=[row.lat, row.lon], radius=PREMIUM_RADIUS_M,
                      color="#31a354", fill=True, fill_opacity=0.04, weight=1).add_to(fg_premium)
    fg_basic.add_to(m)
    fg_premium.add_to(m)

    # public housing heat map
    district_pop = district_diag[["district_code", "population_per_building"]].copy()
    district_pop["population_per_building"] = pd.to_numeric(district_pop["population_per_building"], errors="coerce")
    heat_bldg = buildings_geo[buildings_geo["building_type"].isin(["PRH", "HOS"])].copy()
    heat_bldg = heat_bldg.merge(district_pop, on="district_code", how="left")
    heat_bldg["weight"] = heat_bldg["population_per_building"].fillna(heat_bldg["population_per_building"].median())
    heat_data = heat_bldg[["lat", "lon", "weight"]].dropna().values.tolist()
    if heat_data:
        fg_heat = folium.FeatureGroup(name="Public Housing Density", show=True)
        HeatMap(heat_data, radius=18, blur=14, min_opacity=0.28).add_to(fg_heat)
        fg_heat.add_to(m)

    # private buildings
    private = buildings_geo[buildings_geo["building_type"].eq("Private")].copy()
    fg_private = folium.FeatureGroup(name="Private Buildings", show=True)
    mc_private = MarkerCluster(name="private_cluster")
    for row in private.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=2,
                           color=PURPLE_ACCENT, fill=True, fill_opacity=0.5, weight=1).add_to(mc_private)
    mc_private.add_to(fg_private)
    fg_private.add_to(m)

    # gap markers
    gap_prh = buildings_geo[(buildings_geo["underserved"]) & (buildings_geo["building_type"].isin(["PRH", "HOS"]))].copy()
    gap_private = buildings_geo[(buildings_geo["underserved"]) & (buildings_geo["building_type"].eq("Private"))].copy()
    fg_gap_pub = folium.FeatureGroup(name="Public Housing Gaps", show=True)
    fg_gap_priv = folium.FeatureGroup(name="Private Building Gaps", show=True)
    for row in gap_prh.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=6,
                           color="#e6550d", fill=True, fill_opacity=0.85, weight=2,
                           tooltip=f"Public gap: {row.building_name}").add_to(fg_gap_pub)
    for row in gap_private.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=5,
                           color="#cb181d", fill=True, fill_opacity=0.8, weight=1,
                           tooltip=f"Private gap: {row.building_name}").add_to(fg_gap_priv)
    fg_gap_pub.add_to(m)
    fg_gap_priv.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def build_network_map(recycle_points, fac_network, max_circles):
    """S2c: recycling points + waste management facilities."""
    center_lat = float(recycle_points["lat"].median())
    center_lon = float(recycle_points["lon"].median())
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10.5,
                   tiles="CartoDB Positron", control_scale=True)

    rp = recycle_points.copy()
    rp["access_level"] = rp["access_level"].astype(str)
    basic_pts = rp[rp["access_level"].str.contains("Basic", case=False, na=False)]
    premium_pts = rp[rp["access_level"].str.contains("Premium", case=False, na=False)]
    fg_basic = folium.FeatureGroup(name="Basic Collection Points", show=True)
    fg_premium = folium.FeatureGroup(name="Premium Collection Points", show=True)
    sample_basic = basic_pts.sample(n=min(max_circles, len(basic_pts)), random_state=42)
    sample_premium = premium_pts.sample(n=min(max_circles, len(premium_pts)), random_state=42)
    for row in sample_basic.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=2,
                           color="#93c5fd", fill=True, fill_opacity=0.5, weight=0.5).add_to(fg_basic)
    for row in sample_premium.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=3,
                           color="#31a354", fill=True, fill_opacity=0.7, weight=1).add_to(fg_premium)
    fg_basic.add_to(m)
    fg_premium.add_to(m)

    # waste management facilities
    fac = fac_network.dropna(subset=["lat", "lon"]).copy()
    fg_fac = folium.FeatureGroup(name="Waste Management Facilities", show=True)
    for row in fac.itertuples(index=False):
        radius = max(8, min(22, int(row.assigned_point_count / 80)))
        folium.CircleMarker(
            location=[row.lat, row.lon], radius=radius,
            color="#ef4444", fill=True, fill_color="#ef4444", fill_opacity=0.85, weight=2,
            tooltip=(f"<b>{row.facility_name}</b><br>"
                     f"Assigned points: {row.assigned_point_count}<br>"
                     f"Avg distance: {row.avg_distance_km} km"),
        ).add_to(fg_fac)
        folium.Marker(
            location=[row.lat, row.lon],
            icon=folium.DivIcon(
                html=f"<div style='font-size:10px;font-weight:600;color:#991b1b;"
                     f"white-space:nowrap;text-shadow:1px 1px 2px #fff'>"
                     f"{row.facility_name.split('(')[0].strip()}</div>",
                icon_size=(150, 20), icon_anchor=(75, -8),
            ),
        ).add_to(fg_fac)
    fg_fac.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


# ══════════════════════════════════════════════════════════════════════
# LOAD DATA
# ══════════════════════════════════════════════════════════════════════
data = load_all_data()
recycle_points, buildings_geo = load_geo_layers()

# ══════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:16px 0 12px'>
        <div style='font-size:2rem'>♻️</div>
        <div style='font-weight:700;font-size:1rem;margin-top:4px'>Green Loop</div>
        <div style='color:#86868b;font-size:0.72rem'>Problem → Solution Navigator</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("""
    **Story Flow**
    1. **The Need** — Why must we improve?
    2. **Diagnosis** — Where are the gaps?
    3. **Three-Phase Plan** — How to fix it
    4. **Cost & Impact** — Investment summary
    """)
    st.markdown("---")
    max_circles = st.slider("Map: service circle limit", 150, 1200, 450, 50)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 1 — THE NEED                                            ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 1 &middot; The Need</span>
    <h1>Recovery Rate Has Declined<br>30% in 15 Years</h1>
    <div class='subtitle'>
        168 residents share 1 recycling bin &mdash;
        the problem is <b>efficiency</b>, not quantity
    </div>
</div>
""", unsafe_allow_html=True)

trend = data["trend"]
first_year = trend.iloc[0]
last_year = trend.iloc[-1]
min_row = trend.loc[trend["recovery_rate"].idxmin()]
rate_change = (last_year["recovery_rate"] - first_year["recovery_rate"]) / first_year["recovery_rate"] * 100

c1, c2, c3 = st.columns(3)
c1.metric("2009 Recovery Rate", f"{first_year['recovery_rate']:.1%}")
c2.metric("2024 Recovery Rate", f"{last_year['recovery_rate']:.1%}")
c3.metric("Change", f"{rate_change:.0f}%", delta="15-year decline", delta_color="inverse")

fig_trend = go.Figure()
fig_trend.add_trace(go.Scatter(
    x=trend["year"], y=trend["recovery_rate"] * 100,
    mode='lines+markers', name='Recovery Rate',
    line=dict(color=GREEN_ACCENT, width=3, shape='spline'),
    marker=dict(size=8, color=GREEN_ACCENT, line=dict(width=2, color='white')),
    fill='tozeroy', fillcolor='rgba(34, 197, 94, 0.08)',
    hovertemplate='%{x}: <b>%{y:.1f}%</b><extra></extra>'
))
fig_trend.add_annotation(x=2009, y=49.3, text="49.3%", showarrow=True,
                         arrowhead=0, ax=30, ay=-30, font=dict(size=15, color=GREEN_DARK))
fig_trend.add_annotation(x=int(min_row["year"]), y=float(min_row["recovery_rate"]) * 100,
                         text=f"{float(min_row['recovery_rate']):.1%} (lowest)",
                         showarrow=True, arrowhead=0, ax=0, ay=-35,
                         font=dict(size=14, color=RED_ACCENT))
fig_trend.add_annotation(x=2024, y=34.4, text="34.4%", showarrow=True,
                         arrowhead=0, ax=-30, ay=-30, font=dict(size=15, color=AMBER_ACCENT))
fig_trend.update_layout(**PLOTLY_LAYOUT, height=380,
                        yaxis_title="Recovery Rate (%)", xaxis_title="Year",
                        showlegend=False)
st.plotly_chart(fig_trend, use_container_width=True)

st.markdown("""
<div class='apple-card-red'>
    <b>The core contradiction:</b> Hong Kong has
    <span class='big-num'>8,796</span> recycling collection points
    &mdash; enough to cover every estate within 500m.
    Yet the recovery rate dropped <span class='big-num'>30%</span>.<br>
    The problem is not the <b>number</b> of bins &mdash;
    it's the <b>quality and accessibility</b> of recycling services.
</div>
""", unsafe_allow_html=True)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 2 — DIAGNOSIS                                           ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 2 &middot; Diagnosis</span>
    <h1>151 Buildings Beyond Reach</h1>
    <div class='subtitle'>
        Two types of coverage gaps, plus an overloaded facility network
    </div>
</div>
""", unsafe_allow_html=True)

# ── 2a. Coverage gap map ──
st.markdown("#### Coverage Gap Analysis")
if not recycle_points.empty and not buildings_geo.empty and HAS_FOLIUM:
    gap_map = build_coverage_gap_map(recycle_points, buildings_geo,
                                      data["district"], max_circles)
    st_folium(gap_map, height=580, width=None)
else:
    st.warning("Geographic data not available.")

# Map legend
st.markdown("""
<div class='map-legend'>
    <span><span class='legend-dot' style='background:#2b8cbe'></span> Basic collection points (200m range)</span>
    <span><span class='legend-dot' style='background:#31a354'></span> Premium GREEN@ hubs (1km range)</span>
    <span><span class='legend-dot' style='background:#e6550d'></span> Public housing gaps</span>
    <span><span class='legend-dot' style='background:#cb181d'></span> Private building gaps</span>
    <span><span class='legend-dot' style='background:#7a0177'></span> Private buildings</span>
    <span><span class='legend-line' style='background:linear-gradient(90deg,#fde68a,#f97316,#ef4444)'></span> Population density heatmap</span>
</div>
""", unsafe_allow_html=True)

# ── 2b. Gap breakdown by housing type ──
st.markdown("")
gap_ht = data["gap_ht"]
g1, g2, g3, g4 = st.columns(4)
for col, bt in zip([g1, g2, g3, g4], ["PRH", "HOS", "Private", "Total"]):
    row = gap_ht[gap_ht["building_type"] == bt]
    if not row.empty:
        r = row.iloc[0]
        label = {"PRH": "Public Housing", "HOS": "HOS Estates",
                 "Private": "Private Buildings", "Total": "Total"}[bt]
        col.metric(label, f"{int(r['underserved_count'])} underserved",
                   delta=f"{r['underserved_rate']:.1%} of {int(r['total'])}",
                   delta_color="inverse")

st.markdown("""
<div class='apple-card'>
    <b>Key finding:</b> Private buildings account for
    <span class='big-num'>77.5%</span> of all underserved buildings (117 of 151).
    Public housing (PRH) has near-complete coverage with only 5 gaps.
    This demands <b>two different solutions</b> for two different gap types.
</div>
""", unsafe_allow_html=True)

# ── 2c. Facility network map ──
st.markdown("#### Waste Facility Network")
fac_net = data["fac_network"]
n_facilities = len(fac_net)
total_pts = int(fac_net["assigned_point_count"].sum())
avg_pts = round(total_pts / n_facilities) if n_facilities > 0 else 0
avg_dist = round(fac_net["avg_distance_km"].mean(), 1)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Waste Facilities", f"{n_facilities}")
m2.metric("Collection Points", f"{total_pts:,}")
m3.metric("Avg Points / Facility", f"{avg_pts}")
m4.metric("Avg Transport Distance", f"{avg_dist} km")

if not recycle_points.empty and HAS_FOLIUM:
    net_map = build_network_map(recycle_points, fac_net, max_circles)
    st_folium(net_map, height=520, width=None)

# Network map legend
st.markdown("""
<div class='map-legend'>
    <span><span class='legend-dot' style='background:#93c5fd'></span> Basic collection points</span>
    <span><span class='legend-dot' style='background:#31a354'></span> Premium GREEN@ hubs</span>
    <span><span class='legend-dot' style='background:#ef4444'></span> Waste management facilities (size = load)</span>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class='apple-card-red'>
    <b>Network bottleneck:</b> The top 3 facilities &mdash;
    West Kowloon (<span class='big-num'>1,674</span> pts),
    Shatin (<span class='big-num'>1,576</span> pts),
    Island East (<span class='big-num'>1,395</span> pts) &mdash;
    handle <span class='big-num'>53%</span> of all collection points.
    Average transport distance is <b>{avg_dist} km</b>.
</div>
""", unsafe_allow_html=True)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 3 — THREE-PHASE SOLUTION                                ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 3 &middot; Three-Phase Plan</span>
    <h1>A Three-Phase Plan<br>to Close Every Gap</h1>
    <div class='subtitle'>
        Short-term &rarr; Mid-term &rarr; Long-term, each phase builds on the last
    </div>
</div>
""", unsafe_allow_html=True)

# ── Phase 1: Mobile recycling (short-term) ──
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #22c55e'>
    <div class='timeline-label' style='background:#f0fdf4;color:#166534'>Phase 1 &middot; Short-term &middot; 1-3 months</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### Mobile Recycling for Dispersed Areas")

p1_left, p1_right = st.columns([3, 2])
with p1_left:
    st.markdown("""
    <div class='apple-card-green'>
        <b>Deploy mobile recycling services</b> to reach
        scattered private buildings within weeks &mdash; no construction required.<br><br>
        <b>Street-station mobile points:</b> Temporary recycling booths on sidewalks
        with electronic scales, sorting bins, reward system &amp; tablets.<br>
        <b>Mobile recycling trucks:</b> Converted trucks with integrated sorting bins,
        smart scales &amp; reward terminals, flexibly stopping at different locations.<br><br>
        Effect: <span class='big-num'>&minus;23</span> underserved buildings
        (<span class='big-num'>&minus;15%</span>)<br>
        Annual cost: <span class='big-num'>5.5M HKD</span>
    </div>
    """, unsafe_allow_html=True)

    # Cost comparison card
    st.markdown("""
    <div class='apple-card-amber'>
        <b>Why mobile first?</b> Comparison with direct hub construction:<br><br>
        Direct GREEN@ hubs: <b>8.1M HKD/year</b>, requires <b>12-18 months</b> to build<br>
        Mobile trucks first: <b>5.5M HKD/year</b>, deployable in <b>weeks</b><br><br>
        Mobile trucks provide coverage <span class='big-num'>15 months earlier</span>
        while permanent hubs are being built in parallel.
    </div>
    """, unsafe_allow_html=True)

with p1_right:
    if IMG_STREET_STATION.exists():
        st.image(str(IMG_STREET_STATION), use_column_width=True)
        st.markdown("<div class='img-caption'>GREEN@ Store / Street-station recycling</div>",
                    unsafe_allow_html=True)
    if IMG_MOBILE_TRUCK.exists():
        st.image(str(IMG_MOBILE_TRUCK), use_column_width=True)
        st.markdown("<div class='img-caption'>GREEN@ Mobile recycling truck</div>",
                    unsafe_allow_html=True)

# ── Phase 2: Smart bin upgrade (mid-term) ──
st.markdown("")
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #f59e0b'>
    <div class='timeline-label' style='background:#fffbeb;color:#92400e'>Phase 2 &middot; Mid-term &middot; 3-12 months</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### Smart Bin Upgrade")

net_sum = data["net_summary"]
total_smart = int(net_sum["smart_bin_count"].sum())
total_all = int(net_sum["total_points"].sum())
smart_pct = total_smart / total_all if total_all > 0 else 0

sb1, sb2, sb3 = st.columns(3)
sb1.metric("Current Smart Bins", f"{total_smart:,}", delta=f"{smart_pct:.1%} of total")
sb2.metric("Target Smart Bin %", "40%", delta=f"+{0.4 - smart_pct:.1%} needed")
sb3.metric("Top 50 Priority Upgrades", "50 sites", delta="by population × gap score")

st.markdown("""
<div class='apple-card-amber'>
    <b>Replace basic bins with smart bins</b> in high-density underserved areas.
    Smart bins enable <b>real-time fill monitoring</b>, <b>sorting accuracy tracking</b>,
    and <b>incentive terminal integration</b>. This improves <b>sorting efficiency</b>
    without requiring new construction.
</div>
""", unsafe_allow_html=True)

# Smart bin ratio by district
fig_smart = px.bar(net_sum.sort_values("smart_bin_ratio", ascending=True),
                   x="smart_bin_ratio", y="district",
                   orientation="h",
                   color="smart_bin_ratio",
                   color_continuous_scale=["#fef2f2", "#22c55e"])
fig_smart.update_xaxes(tickformat=".0%")
fig_smart.update_layout(**{**PLOTLY_LAYOUT, "margin": dict(t=10, b=30, l=10, r=10)},
                        height=420, showlegend=False, coloraxis_showscale=False,
                        xaxis_title="Smart Bin Ratio", yaxis_title="District")
st.plotly_chart(fig_smart, use_container_width=True)

# ── Phase 3: New GREEN@ hubs (long-term) ──
st.markdown("")
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #3b82f6'>
    <div class='timeline-label' style='background:#eff6ff;color:#1e40af'>Phase 3 &middot; Long-term &middot; 12-18 months</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### New GREEN@ Premium Hubs")

st.markdown("""
<div class='apple-card-blue'>
    <b>Build 5-7 new GREEN@-level hubs</b> at data-optimised locations.
    Each hub provides full-service recycling: e-waste, food waste, clothes,
    plus incentive systems (reward points, gift redemption).<br><br>
    For public housing and dense estates where <b>incentive mechanisms
    work best</b> due to concentrated foot traffic.<br><br>
    Effect: <span class='big-num'>&minus;45</span> underserved buildings
    (<span class='big-num'>&minus;30%</span>)<br>
    Population proxy: <span class='big-num'>237,600</span> residents<br>
    Annual cost: <span class='big-num'>8.1M HKD</span>
</div>
""", unsafe_allow_html=True)

st.markdown("#### Top 10 Optimal Sites")
top10 = data["top10"]
show_top10 = top10[["rank", "district_code", "building_name",
                    "marginal_reduction_buildings", "marginal_reduction_population",
                    "cumulative_reduction_buildings"]].copy()
show_top10.columns = ["#", "District", "Location", "Marginal", "Pop.", "Cumulative"]
show_top10["Pop."] = show_top10["Pop."].apply(lambda x: f"{x/1000:.0f}K")
st.dataframe(show_top10, hide_index=True, use_container_width=True)

# ── Projected improvement ──
st.markdown("")
st.markdown("#### Pilot recovery target")
st.caption("A 3 percentage point increase is a pilot target. The siting model estimates building access. Evaluate recovery separately with measured quantities before and after rollout.")

# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 4 — COST & IMPACT                                       ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 4 &middot; Investment &amp; Impact</span>
    <h1>Modeled A+B scenario:<br>HK$12.51M/year</h1>
    <div class='subtitle'>
        56 fewer underserved sample buildings. The 298K population estimate uses district weights.
    </div>
</div>
""", unsafe_allow_html=True)

# 4a. Cost summary table
cost_df = data["impact"][["scenario", "annual_cost_mhkd", "delta_underserved_count_vs_baseline"]].copy()
cost_df.columns = ["Scenario", "Annual cost (HK$ million)", "Fewer underserved buildings"]
st.caption("A+B assumes an 8% saving on combined operating costs. The separate smart-bin allowance of about HK$2M/year is outside this model.")
st.dataframe(cost_df, hide_index=True, use_container_width=True)

# 4b. Grouped bar chart: reduction vs cost
impact = data["impact"]
compare = impact[impact["scenario"] != "Baseline"].copy()
compare["reduction"] = compare["delta_underserved_count_vs_baseline"].abs()

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    name="Underserved Reduction",
    x=compare["scenario"], y=compare["reduction"],
    marker_color=GREEN_ACCENT,
    text=compare["reduction"].apply(lambda x: f"-{int(x)}"),
    textposition="outside",
    textfont=dict(size=PLOTLY_FONT, weight=700),
))
fig_compare.add_trace(go.Bar(
    name="Annual Cost (M HKD)",
    x=compare["scenario"], y=compare["annual_cost_mhkd"],
    marker_color=BLUE_ACCENT,
    text=compare["annual_cost_mhkd"].apply(lambda x: f"{x:.1f}M"),
    textposition="outside",
    textfont=dict(size=PLOTLY_FONT, weight=700),
    yaxis="y2",
))
_compare_layout = {k: v for k, v in PLOTLY_LAYOUT.items() if k not in ("xaxis", "yaxis")}
fig_compare.update_layout(
    **_compare_layout,
    height=420,
    barmode="group",
    yaxis=dict(title="Buildings Reduced", gridcolor="#f0f0f0", linecolor="#e5e5e7"),
    yaxis2=dict(title="Annual Cost (M HKD)", overlaying="y", side="right",
                gridcolor="rgba(0,0,0,0)", linecolor="#e5e5e7"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5,
                font=dict(size=PLOTLY_FONT)),
)
st.plotly_chart(fig_compare, use_container_width=True)

# 4c. Recommendation cards
st.markdown("")
d1, d2, d3 = st.columns(3)
with d1:
    st.markdown("""
    <div class='apple-card-green'>
        <b>Phase 1</b><br>
        Mobile Recycling<br><br>
        Deploy within weeks<br>
        Cover urgent gaps<br>
        <span class='big-num'>5.5M HKD/year</span>
    </div>
    """, unsafe_allow_html=True)
with d2:
    st.markdown("""
    <div class='apple-card-amber'>
        <b>Phase 2-3</b><br>
        Smart Bins + New Hubs<br><br>
        Upgrade network quality<br>
        Build permanent coverage<br>
        <span class='big-num'>10.1M HKD/year</span>
    </div>
    """, unsafe_allow_html=True)
with d3:
    st.markdown("""
    <div class='apple-card' style='border: 2px solid #1d1d1f'>
        <b>Final Goal</b><br>
        Full Coverage Network<br><br>
        Smart bins in every dense area,<br>
        GREEN@ hub in every district.<br>
        <span class='big-num'>No community left behind.</span>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════════════════════════════════
st.markdown("""
<div class='footer'>
    Green Loop &middot; CUHK Data Hack 2026 &middot; From Quantity to Efficiency in Recycling
</div>
""", unsafe_allow_html=True)
