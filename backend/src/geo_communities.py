"""
Geography tree for community selection (country → … → compound).

Hong Kong leaves are loaded from Hackathon / data.gov.hk–derived CSVs shipped under
`data/hk_prh_estates.csv` (PRH) and `data/hk_hos_courts.csv` (HOS), extracted from
the project’s HACKATHON package (HA open data). If those files are missing, only
the legacy mainland demo regions are available under 中国.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from typing import Any, Iterator

# --- Legacy demo regions (广东省 / 浙江省) ---------------------------------
_LEGACY_CHINA_MAINLAND: dict[str, Any] = {
    "广东省": {
        "深圳市": {
            "南山区": {
                "桃园街道": ["学府小区", "水木华庭", "园丁楼小区"],
                "粤海街道": ["滨海之窗", "科技生态园公寓", "南园欣苑"],
            },
            "福田区": {
                "莲花街道": ["黄埔雅苑", "福中社区花园"],
                "华富街道": ["航苑小区", "田面花园"],
            },
        },
        "广州市": {
            "天河区": {
                "猎德街道": ["凯旋新世界", "誉峰园", "中海花城湾"],
                "冼村街道": ["保利心语花园", "高德公馆"],
            },
        },
    },
    "浙江省": {
        "杭州市": {
            "西湖区": {
                "文新街道": ["桂花城", "南都德加", "春天花园"],
                "翠苑街道": ["学院春晓", "梧桐公寓"],
            },
        },
    },
}

_LEGACY_SG: dict[str, Any] = {
    "新加坡": {
        "中区": {
            "市中心": {
                "滨海湾": ["Marina One Residences", "The Sail"],
                "牛车水": ["People's Park Complex", "Chinatown Plaza"],
            },
        },
    },
}

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# HA API English region → 市级（用于与省「香港特别行政区」衔接）
_REGION_EN_TO_CITY_ZH: dict[str, str] = {
    "Hong Kong Island": "香港岛",
    "Kowloon": "九龙",
    "New Territories": "新界",
}

# 常见区级英文名 → 中文（政府统计分区习惯）
_DISTRICT_EN_TO_ZH: dict[str, str] = {
    "Central & Western": "中西区",
    "Wan Chai": "湾仔区",
    "Eastern": "东区",
    "Southern": "南区",
    "Yau Tsim Mong": "油尖旺区",
    "Sham Shui Po": "深水埗区",
    "Kowloon City": "九龙城区",
    "Wong Tai Sin": "黄大仙区",
    "Kwun Tong": "观塘区",
    "Kwai Tsing": "葵青区",
    "Tsuen Wan": "荃湾区",
    "Tuen Mun": "屯门区",
    "Yuen Long": "元朗区",
    "North": "北区",
    "Tai Po": "大埔区",
    "Sha Tin": "沙田区",
    "Sai Kung": "西贡区",
    "Islands": "离岛区",
}

_STREET_PRH = "公共租住房屋（房委会 PRH）"
_STREET_HOS = "居者有其屋等（HOS / 相关计划）"

_HK_PROVINCE = "香港特别行政区"


def _load_hk_tree_from_csv() -> dict[str, Any] | None:
    """
    Build: 市(三大区域) → 区 → 房屋类型 → [屋邨/屋苑英文名列表]
    Returns None if data files are missing.
    """
    prh_path = _DATA_DIR / "hk_prh_estates.csv"
    hos_path = _DATA_DIR / "hk_hos_courts.csv"
    if not prh_path.is_file() or not hos_path.is_file():
        return None

    # city -> district -> street -> set of names
    buckets: dict[str, dict[str, dict[str, set[str]]]] = {}

    def touch(region_en: str, district_en: str) -> dict[str, set[str]]:
        city = _REGION_EN_TO_CITY_ZH.get(region_en.strip(), region_en.strip())
        dist_zh = _DISTRICT_EN_TO_ZH.get(district_en.strip(), district_en.strip())
        if city not in buckets:
            buckets[city] = {}
        if dist_zh not in buckets[city]:
            buckets[city][dist_zh] = {_STREET_PRH: set(), _STREET_HOS: set()}
        return buckets[city][dist_zh]

    with prh_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            region = (row.get("region_name") or "").strip()
            dist = (row.get("district_name") or "").strip()
            estate = (row.get("estate_name") or "").strip()
            if not region or not dist or not estate:
                continue
            touch(region, dist)[_STREET_PRH].add(estate)

    with hos_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            region = (row.get("region_name") or "").strip()
            dist = (row.get("district_name") or "").strip()
            estate = (row.get("estate_name") or "").strip()
            if not region or not dist or not estate:
                continue
            touch(region, dist)[_STREET_HOS].add(estate)

    out: dict[str, Any] = {}
    for city, dist_map in sorted(buckets.items()):
        city_node: dict[str, Any] = {}
        for dist_zh, street_map in sorted(dist_map.items()):
            street_node: dict[str, list[str]] = {}
            for street_key in (_STREET_PRH, _STREET_HOS):
                names = street_map.get(street_key, set())
                if not names:
                    continue
                street_node[street_key] = sorted(names, key=lambda s: s.lower())
            if street_node:
                city_node[dist_zh] = street_node
        if city_node:
            out[city] = city_node

    return out if out else None


def _build_geo_tree() -> dict[str, Any]:
    china: dict[str, Any] = {}
    hk = _load_hk_tree_from_csv()
    if hk:
        china[_HK_PROVINCE] = hk
    china.update(_LEGACY_CHINA_MAINLAND)
    return {
        "中国": china,
        "新加坡": _LEGACY_SG,
    }


GEO_TREE: dict[str, Any] = _build_geo_tree()


def path_community_id(parts: tuple[str, ...]) -> str:
    """Stable community id from full geographic path."""
    key = "|".join(parts)
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:14]
    return f"comm_{h}"


def community_display_name(parts: tuple[str, ...]) -> str:
    country, province, city, district, street, compound = parts
    if country == "新加坡":
        return f"{district} · {street} · {compound}"
    if province == _HK_PROVINCE:
        return f"{city}{district} · {street} · {compound}"
    return f"{city}{district} {street} · {compound}"


def iter_geo_leaves() -> Iterator[tuple[tuple[str, ...], str, str]]:
    """Yield (path_tuple, community_id, display_name)."""
    for country, p1 in GEO_TREE.items():
        for province, p2 in p1.items():
            for city, p3 in p2.items():
                for district, p4 in p3.items():
                    for street, compounds in p4.items():
                        for compound in compounds:
                            path = (country, province, city, district, street, compound)
                            cid = path_community_id(path)
                            name = community_display_name(path)
                            yield path, cid, name


def path_for_community_id(target_id: str) -> tuple[str, ...] | None:
    for path, cid, _ in iter_geo_leaves():
        if cid == target_id:
            return path
    return None
