"""
Green Loop Dashboard v5 — 繁體中文版
4-Section story: 需求 → 診斷 → 三階段方案 → 成本與效果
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
    page_title="Green Loop — 香港回收服務缺口分析",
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
    """S2a: 三層覆蓋缺口地圖"""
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

    fg_basic = folium.FeatureGroup(name=f"基礎服務圈 ({BASIC_RADIUS_M}m)", show=True)
    fg_premium = folium.FeatureGroup(name=f"高級服務圈 ({PREMIUM_RADIUS_M}m)", show=True)
    for row in basic.itertuples(index=False):
        folium.Circle(location=[row.lat, row.lon], radius=BASIC_RADIUS_M,
                      color="#2b8cbe", fill=True, fill_opacity=0.05, weight=1).add_to(fg_basic)
    for row in premium.itertuples(index=False):
        folium.Circle(location=[row.lat, row.lon], radius=PREMIUM_RADIUS_M,
                      color="#31a354", fill=True, fill_opacity=0.04, weight=1).add_to(fg_premium)
    fg_basic.add_to(m)
    fg_premium.add_to(m)

    # 公屋人口熱力圖
    district_pop = district_diag[["district_code", "population_per_building"]].copy()
    district_pop["population_per_building"] = pd.to_numeric(district_pop["population_per_building"], errors="coerce")
    heat_bldg = buildings_geo[buildings_geo["building_type"].isin(["PRH", "HOS"])].copy()
    heat_bldg = heat_bldg.merge(district_pop, on="district_code", how="left")
    heat_bldg["weight"] = heat_bldg["population_per_building"].fillna(heat_bldg["population_per_building"].median())
    heat_data = heat_bldg[["lat", "lon", "weight"]].dropna().values.tolist()
    if heat_data:
        fg_heat = folium.FeatureGroup(name="公屋人口密度", show=True)
        HeatMap(heat_data, radius=18, blur=14, min_opacity=0.28).add_to(fg_heat)
        fg_heat.add_to(m)

    # 私人樓宇
    private = buildings_geo[buildings_geo["building_type"].eq("Private")].copy()
    fg_private = folium.FeatureGroup(name="私人樓宇", show=True)
    mc_private = MarkerCluster(name="private_cluster")
    for row in private.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=2,
                           color=PURPLE_ACCENT, fill=True, fill_opacity=0.5, weight=1).add_to(mc_private)
    mc_private.add_to(fg_private)
    fg_private.add_to(m)

    # 缺口標記
    gap_prh = buildings_geo[(buildings_geo["underserved"]) & (buildings_geo["building_type"].isin(["PRH", "HOS"]))].copy()
    gap_private = buildings_geo[(buildings_geo["underserved"]) & (buildings_geo["building_type"].eq("Private"))].copy()
    fg_gap_pub = folium.FeatureGroup(name="公屋覆蓋缺口", show=True)
    fg_gap_priv = folium.FeatureGroup(name="私樓覆蓋缺口", show=True)
    for row in gap_prh.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=6,
                           color="#e6550d", fill=True, fill_opacity=0.85, weight=2,
                           tooltip=f"公屋缺口：{row.building_name}").add_to(fg_gap_pub)
    for row in gap_private.itertuples(index=False):
        folium.CircleMarker(location=[row.lat, row.lon], radius=5,
                           color="#cb181d", fill=True, fill_opacity=0.8, weight=1,
                           tooltip=f"私樓缺口：{row.building_name}").add_to(fg_gap_priv)
    fg_gap_pub.add_to(m)
    fg_gap_priv.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    return m


def build_network_map(recycle_points, fac_network, max_circles):
    """S2c: 回收點 + 廢物管理設施網絡"""
    center_lat = float(recycle_points["lat"].median())
    center_lon = float(recycle_points["lon"].median())
    m = folium.Map(location=[center_lat, center_lon], zoom_start=10.5,
                   tiles="CartoDB Positron", control_scale=True)

    rp = recycle_points.copy()
    rp["access_level"] = rp["access_level"].astype(str)
    basic_pts = rp[rp["access_level"].str.contains("Basic", case=False, na=False)]
    premium_pts = rp[rp["access_level"].str.contains("Premium", case=False, na=False)]
    fg_basic = folium.FeatureGroup(name="基礎回收點", show=True)
    fg_premium = folium.FeatureGroup(name="高級回收點", show=True)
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

    # 廢物管理設施
    fac = fac_network.dropna(subset=["lat", "lon"]).copy()
    fg_fac = folium.FeatureGroup(name="廢物管理設施", show=True)
    for row in fac.itertuples(index=False):
        radius = max(8, min(22, int(row.assigned_point_count / 80)))
        folium.CircleMarker(
            location=[row.lat, row.lon], radius=radius,
            color="#ef4444", fill=True, fill_color="#ef4444", fill_opacity=0.85, weight=2,
            tooltip=(f"<b>{row.facility_name}</b><br>"
                     f"服務回收點：{row.assigned_point_count}<br>"
                     f"平均距離：{row.avg_distance_km} km"),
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
        <div style='color:#86868b;font-size:0.72rem'>問題 → 方案導覽</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("""
    **敘事流程**
    1. **需求** — 為什麼必須改善？
    2. **診斷** — 缺口在哪裡？
    3. **三階段方案** — 如何解決？
    4. **成本與效果** — 投資摘要
    """)
    st.markdown("---")
    max_circles = st.slider("地圖：服務圈渲染上限", 150, 1200, 450, 50)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 1 — 需求                                                ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 1 &middot; 需求</span>
    <h1>回收率 15 年間<br>下跌 30%</h1>
    <div class='subtitle'>
        168 位居民共用 1 個回收桶 &mdash;
        問題在於<b>效率</b>，而非數量
    </div>
</div>
""", unsafe_allow_html=True)

trend = data["trend"]
first_year = trend.iloc[0]
last_year = trend.iloc[-1]
min_row = trend.loc[trend["recovery_rate"].idxmin()]
rate_change = (last_year["recovery_rate"] - first_year["recovery_rate"]) / first_year["recovery_rate"] * 100

c1, c2, c3 = st.columns(3)
c1.metric("2009 回收率", f"{first_year['recovery_rate']:.1%}")
c2.metric("2024 回收率", f"{last_year['recovery_rate']:.1%}")
c3.metric("變化", f"{rate_change:.0f}%", delta="15 年跌幅", delta_color="inverse")

fig_trend = go.Figure()
fig_trend.add_trace(go.Scatter(
    x=trend["year"], y=trend["recovery_rate"] * 100,
    mode='lines+markers', name='回收率',
    line=dict(color=GREEN_ACCENT, width=3, shape='spline'),
    marker=dict(size=8, color=GREEN_ACCENT, line=dict(width=2, color='white')),
    fill='tozeroy', fillcolor='rgba(34, 197, 94, 0.08)',
    hovertemplate='%{x}: <b>%{y:.1f}%</b><extra></extra>'
))
fig_trend.add_annotation(x=2009, y=49.3, text="49.3%", showarrow=True,
                         arrowhead=0, ax=30, ay=-30, font=dict(size=15, color=GREEN_DARK))
fig_trend.add_annotation(x=int(min_row["year"]), y=float(min_row["recovery_rate"]) * 100,
                         text=f"{float(min_row['recovery_rate']):.1%}（最低）",
                         showarrow=True, arrowhead=0, ax=0, ay=-35,
                         font=dict(size=14, color=RED_ACCENT))
fig_trend.add_annotation(x=2024, y=34.4, text="34.4%", showarrow=True,
                         arrowhead=0, ax=-30, ay=-30, font=dict(size=15, color=AMBER_ACCENT))
fig_trend.update_layout(**PLOTLY_LAYOUT, height=380,
                        yaxis_title="回收率 (%)", xaxis_title="年份",
                        showlegend=False)
st.plotly_chart(fig_trend, use_container_width=True)

st.markdown("""
<div class='apple-card-red'>
    <b>核心矛盾：</b>香港擁有
    <span class='big-num'>8,796</span> 個回收收集點
    &mdash; 足以讓每個屋苑在 500 米內觸達。
    然而回收率卻下跌了 <span class='big-num'>30%</span>。<br>
    問題不在於回收桶的<b>數量</b> &mdash;
    而在於回收服務的<b>質量與可達性</b>。
</div>
""", unsafe_allow_html=True)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 2 — 診斷                                                ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 2 &middot; 診斷</span>
    <h1>151 棟建築超出覆蓋範圍</h1>
    <div class='subtitle'>
        兩類覆蓋缺口，加上超負荷的設施網絡
    </div>
</div>
""", unsafe_allow_html=True)

# ── 2a. 覆蓋缺口地圖 ──
st.markdown("#### 覆蓋缺口分析")
if not recycle_points.empty and not buildings_geo.empty and HAS_FOLIUM:
    gap_map = build_coverage_gap_map(recycle_points, buildings_geo,
                                      data["district"], max_circles)
    st_folium(gap_map, height=580, width=None)
else:
    st.warning("地理數據不可用。")

# 地圖圖例
st.markdown("""
<div class='map-legend'>
    <span><span class='legend-dot' style='background:#2b8cbe'></span> 基礎回收點（200m 範圍）</span>
    <span><span class='legend-dot' style='background:#31a354'></span> GREEN@ 高級站（1km 範圍）</span>
    <span><span class='legend-dot' style='background:#e6550d'></span> 公屋覆蓋缺口</span>
    <span><span class='legend-dot' style='background:#cb181d'></span> 私樓覆蓋缺口</span>
    <span><span class='legend-dot' style='background:#7a0177'></span> 私人樓宇</span>
    <span><span class='legend-line' style='background:linear-gradient(90deg,#fde68a,#f97316,#ef4444)'></span> 人口密度熱力圖</span>
</div>
""", unsafe_allow_html=True)

# ── 2b. 按房屋類型分類缺口 ──
st.markdown("")
gap_ht = data["gap_ht"]
g1, g2, g3, g4 = st.columns(4)
for col, bt in zip([g1, g2, g3, g4], ["PRH", "HOS", "Private", "Total"]):
    row = gap_ht[gap_ht["building_type"] == bt]
    if not row.empty:
        r = row.iloc[0]
        label = {"PRH": "公共房屋", "HOS": "居屋",
                 "Private": "私人樓宇", "Total": "總計"}[bt]
        col.metric(label, f"{int(r['underserved_count'])} 棟欠服務",
                   delta=f"{r['underserved_rate']:.1%}（共 {int(r['total'])} 棟）",
                   delta_color="inverse")

st.markdown("""
<div class='apple-card'>
    <b>關鍵發現：</b>私人樓宇佔所有欠服務建築的
    <span class='big-num'>77.5%</span>（151 棟中的 117 棟）。
    公共房屋（公屋）幾乎完全覆蓋，僅有 5 棟缺口。
    這要求針對兩種不同缺口類型提供<b>兩種不同的解決方案</b>。
</div>
""", unsafe_allow_html=True)

# ── 2c. 設施網絡地圖 ──
st.markdown("#### 廢物處理設施網絡")
fac_net = data["fac_network"]
n_facilities = len(fac_net)
total_pts = int(fac_net["assigned_point_count"].sum())
avg_pts = round(total_pts / n_facilities) if n_facilities > 0 else 0
avg_dist = round(fac_net["avg_distance_km"].mean(), 1)

m1, m2, m3, m4 = st.columns(4)
m1.metric("廢物處理設施", f"{n_facilities}")
m2.metric("回收收集點", f"{total_pts:,}")
m3.metric("平均每設施服務點數", f"{avg_pts}")
m4.metric("平均運輸距離", f"{avg_dist} km")

if not recycle_points.empty and HAS_FOLIUM:
    net_map = build_network_map(recycle_points, fac_net, max_circles)
    st_folium(net_map, height=520, width=None)

# 網絡地圖圖例
st.markdown("""
<div class='map-legend'>
    <span><span class='legend-dot' style='background:#93c5fd'></span> 基礎回收點</span>
    <span><span class='legend-dot' style='background:#31a354'></span> GREEN@ 高級站</span>
    <span><span class='legend-dot' style='background:#ef4444'></span> 廢物管理設施（大小 = 負載量）</span>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class='apple-card-red'>
    <b>網絡瓶頸：</b>排名前三的設施 &mdash;
    西九龍（<span class='big-num'>1,674</span> 個點）、
    沙田（<span class='big-num'>1,576</span> 個點）、
    港島東（<span class='big-num'>1,395</span> 個點）&mdash;
    處理了全港 <span class='big-num'>53%</span> 的回收點。
    平均運輸距離為 <b>{avg_dist} km</b>。
</div>
""", unsafe_allow_html=True)


# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 3 — 三階段方案                                           ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 3 &middot; 三階段方案</span>
    <h1>三階段遞進計劃<br>消除每一個缺口</h1>
    <div class='subtitle'>
        短期 &rarr; 中期 &rarr; 長期，每一階段建立在上一階段基礎之上
    </div>
</div>
""", unsafe_allow_html=True)

# ── 第一階段：流動回收（短期）──
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #22c55e'>
    <div class='timeline-label' style='background:#f0fdf4;color:#166534'>第一階段 &middot; 短期 &middot; 1-3 個月</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### 流動回收服務覆蓋分散區域")

p1_left, p1_right = st.columns([3, 2])
with p1_left:
    st.markdown("""
    <div class='apple-card-green'>
        <b>部署流動回收服務</b>，在數週內觸達
        分散的私人樓宇 &mdash; 無需建設工程。<br><br>
        <b>街站式流動點：</b>設於行人道的臨時回收攤位，
        配備電子磅、分類桶、獎勵系統及平板電腦。<br>
        <b>流動回收車：</b>改裝貨車配備分類桶、
        智能磅及獎勵終端，靈活停靠不同位置。<br><br>
        效果：<span class='big-num'>&minus;23</span> 棟欠服務建築
        （<span class='big-num'>&minus;15%</span>）<br>
        年度成本：<span class='big-num'>550 萬港元</span>
    </div>
    """, unsafe_allow_html=True)

    # 成本對比卡片
    st.markdown("""
    <div class='apple-card-amber'>
        <b>為什麼先用流動方案？</b>與直接建站比較：<br><br>
        直接建 GREEN@ 站：<b>810 萬港元/年</b>，需要 <b>12-18 個月</b>建設<br>
        先用流動車：<b>550 萬港元/年</b>，<b>數週內</b>可部署<br><br>
        流動車讓覆蓋提前 <span class='big-num'>15 個月</span>，
        同時永久站點可在後台並行建設。
    </div>
    """, unsafe_allow_html=True)

with p1_right:
    if IMG_STREET_STATION.exists():
        st.image(str(IMG_STREET_STATION), use_column_width=True)
        st.markdown("<div class='img-caption'>GREEN@ Store / 街站式回收</div>",
                    unsafe_allow_html=True)
    if IMG_MOBILE_TRUCK.exists():
        st.image(str(IMG_MOBILE_TRUCK), use_column_width=True)
        st.markdown("<div class='img-caption'>GREEN@ 流動回收車</div>",
                    unsafe_allow_html=True)

# ── 第二階段：智能桶升級（中期）──
st.markdown("")
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #f59e0b'>
    <div class='timeline-label' style='background:#fffbeb;color:#92400e'>第二階段 &middot; 中期 &middot; 3-12 個月</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### 智能回收桶升級")

net_sum = data["net_summary"]
total_smart = int(net_sum["smart_bin_count"].sum())
total_all = int(net_sum["total_points"].sum())
smart_pct = total_smart / total_all if total_all > 0 else 0

sb1, sb2, sb3 = st.columns(3)
sb1.metric("現有智能桶", f"{total_smart:,}", delta=f"佔總數 {smart_pct:.1%}")
sb2.metric("目標智能桶比例", "40%", delta=f"需增加 +{0.4 - smart_pct:.1%}")
sb3.metric("優先升級站點", "50 個", delta="按人口 × 缺口評分")

st.markdown("""
<div class='apple-card-amber'>
    <b>將基礎回收桶升級為智能桶</b>，優先覆蓋高密度欠服務區域。
    智能桶可實現<b>即時容量監控</b>、<b>分類準確率追蹤</b>
    及<b>積分獎勵終端整合</b>。在無需新建設施的情況下
    提升<b>分類效率</b>。
</div>
""", unsafe_allow_html=True)

# 各區智能桶比例
fig_smart = px.bar(net_sum.sort_values("smart_bin_ratio", ascending=True),
                   x="smart_bin_ratio", y="district",
                   orientation="h",
                   color="smart_bin_ratio",
                   color_continuous_scale=["#fef2f2", "#22c55e"])
fig_smart.update_xaxes(tickformat=".0%")
fig_smart.update_layout(**{**PLOTLY_LAYOUT, "margin": dict(t=10, b=30, l=10, r=10)},
                        height=420, showlegend=False, coloraxis_showscale=False,
                        xaxis_title="智能桶比例", yaxis_title="地區")
st.plotly_chart(fig_smart, use_container_width=True)

# ── 第三階段：新建 GREEN@ 站（長期）──
st.markdown("")
st.markdown("""
<div class='timeline-item' style='border-left: 5px solid #3b82f6'>
    <div class='timeline-label' style='background:#eff6ff;color:#1e40af'>第三階段 &middot; 長期 &middot; 12-18 個月</div>
</div>
""", unsafe_allow_html=True)

st.markdown("#### 新建 GREEN@ 高級回收站")

st.markdown("""
<div class='apple-card-blue'>
    <b>在數據優化選址建設 5-7 個新 GREEN@ 級別站點</b>。
    每個站點提供全方位回收服務：電子廢物、廚餘、舊衣物，
    並配備獎勵系統（積分、禮品兌換）。<br><br>
    適用於公屋及高密度屋苑，因集中的人流量使
    <b>激勵機制效果最佳</b>。<br><br>
    效果：<span class='big-num'>&minus;45</span> 棟欠服務建築
    （<span class='big-num'>&minus;30%</span>）<br>
    人口代理估算：<span class='big-num'>237,600</span> 位居民<br>
    年度成本：<span class='big-num'>810 萬港元</span>
</div>
""", unsafe_allow_html=True)

st.markdown("#### 最優選址 Top 10")
top10 = data["top10"]
show_top10 = top10[["rank", "district_code", "building_name",
                    "marginal_reduction_buildings", "marginal_reduction_population",
                    "cumulative_reduction_buildings"]].copy()
show_top10.columns = ["#", "地區", "位置", "邊際減少", "受惠人口", "累計減少"]
show_top10["受惠人口"] = show_top10["受惠人口"].apply(lambda x: f"{x/1000:.0f}K")
st.dataframe(show_top10, hide_index=True, use_container_width=True)

# ── 預計改善 ──
st.markdown("")
st.markdown("#### 回收率試點目標")
st.caption("回收率提升 3 個百分點是試點目標。選址模型估算建築服務範圍，實際回收率需以試點前後的回收量驗證。")

# ╔════════════════════════════════════════════════════════════════════╗
# ║  SECTION 4 — 成本與效果                                           ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

st.markdown("""
<div class='section-header'>
    <span class='section-num'>Section 4 &middot; 投資與效果</span>
    <h1>A+B 模型情境：<br>1,251 萬港元/年</h1>
    <div class='subtitle'>
        模型估計少 56 棟欠服務建築；29.8 萬為按區人口推算的代理值
    </div>
</div>
""", unsafe_allow_html=True)

# 4a. 成本摘要表
cost_df = data["impact"][["scenario", "annual_cost_mhkd", "delta_underserved_count_vs_baseline"]].copy()
cost_df.columns = ["情境", "年成本（百萬港元）", "欠服務建築減少數"]
st.caption("A+B 按兩方案成本合計再扣 8% 協同效益。智能桶另估每年約 200 萬港元，未計入 A+B。")
st.dataframe(cost_df, hide_index=True, use_container_width=True)

# 4b. 分組柱狀圖：減少量 vs 成本
impact = data["impact"]
compare = impact[impact["scenario"] != "Baseline"].copy()
compare["reduction"] = compare["delta_underserved_count_vs_baseline"].abs()

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    name="欠服務減少量",
    x=compare["scenario"], y=compare["reduction"],
    marker_color=GREEN_ACCENT,
    text=compare["reduction"].apply(lambda x: f"-{int(x)}"),
    textposition="outside",
    textfont=dict(size=PLOTLY_FONT, weight=700),
))
fig_compare.add_trace(go.Bar(
    name="年度成本（百萬港元）",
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
    yaxis=dict(title="減少建築數", gridcolor="#f0f0f0", linecolor="#e5e5e7"),
    yaxis2=dict(title="年度成本（百萬港元）", overlaying="y", side="right",
                gridcolor="rgba(0,0,0,0)", linecolor="#e5e5e7"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5,
                font=dict(size=PLOTLY_FONT)),
)
st.plotly_chart(fig_compare, use_container_width=True)

# 4c. 建議卡片
st.markdown("")
d1, d2, d3 = st.columns(3)
with d1:
    st.markdown("""
    <div class='apple-card-green'>
        <b>第一階段</b><br>
        流動回收服務<br><br>
        數週內部署<br>
        覆蓋急需區域<br>
        <span class='big-num'>550 萬港元/年</span>
    </div>
    """, unsafe_allow_html=True)
with d2:
    st.markdown("""
    <div class='apple-card-amber'>
        <b>第二、三階段</b><br>
        智能桶 + 新建站點<br><br>
        升級網絡質量<br>
        建設永久覆蓋<br>
        <span class='big-num'>1,010 萬港元/年</span>
    </div>
    """, unsafe_allow_html=True)
with d3:
    st.markdown("""
    <div class='apple-card' style='border: 2px solid #1d1d1f'>
        <b>最終目標</b><br>
        全覆蓋網絡<br><br>
        每個高密度區域都有智能桶，<br>
        每個地區都有 GREEN@ 站。<br>
        <span class='big-num'>不讓任何社區被遺漏。</span>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════════════════════════════════
st.markdown("""
<div class='footer'>
    Green Loop &middot; CUHK Data Hack 2026 &middot; 從數量到效率的回收轉型
</div>
""", unsafe_allow_html=True)
