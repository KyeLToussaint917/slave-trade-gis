"""Shared data loading and geocoding helpers for every page of the site."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

# Colour per national flag, reused on every chart so a flag keeps its colour.
FLAG_COLORS = {
    "Portugal / Brazil": "#2a9d8f",
    "Great Britain": "#e63946",
    "France": "#457b9d",
    "Spain / Uruguay": "#f4a261",
    "Netherlands": "#e76f51",
    "USA": "#8d5fd3",
    "Denmark / Baltic": "#6c757d",
    "Other": "#b5b5b5",
}
FLAG_ORDER = list(FLAG_COLORS)

EMBARK_ORDER = [
    "Senegambia and offshore Atlantic",
    "Sierra Leone",
    "Windward Coast",
    "Gold Coast",
    "Bight of Benin",
    "Bight of Biafra and Gulf of Guinea islands",
    "West Central Africa and St. Helena",
    "Southeast Africa and Indian Ocean islands",
]

LABEL_COLS = [
    "NATINIMP_LAB", "MJBYPTIMP_LAB", "MAJBYIMP_LAB", "MAJBYIMP1_LAB",
    "MJSLPTIMP_LAB", "MJSELIMP_LAB", "MJSELIMP1_LAB",
    "PTDEPIMP_LAB", "DEPTREGIMP_LAB", "DEPTREGIMP1_LAB",
    "FATE_LAB", "FATE2_LAB", "FATE3_LAB", "FATE4_LAB", "RESISTANCE_LAB", "RIG_LAB",
]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in kilometres (vectorised)."""
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dlmb = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


@lru_cache(maxsize=1)
def gazetteer() -> pd.DataFrame:
    g = pd.read_csv(DATA / "gazetteer.csv", comment="#")
    g["name"] = g["name"].str.strip()
    return g


def _geocode(df: pd.DataFrame, port_col: str, region_col: str, role: str, prefix: str) -> pd.DataFrame:
    """Port coordinates first; fall back to the region's representative point."""
    g = gazetteer()
    ports = g[g.level == "port"].drop_duplicates("name").set_index("name")[["lat", "lon"]]
    regions = g[(g.level == "region") & (g.role == role)].set_index("name")[["lat", "lon"]]

    p = df[port_col].map(ports["lat"]), df[port_col].map(ports["lon"])
    r = df[region_col].map(regions["lat"]), df[region_col].map(regions["lon"])
    df[f"{prefix}_lat"] = p[0].fillna(r[0])
    df[f"{prefix}_lon"] = p[1].fillna(r[1])
    df[f"{prefix}_geo"] = np.select(
        [p[0].notna(), r[0].notna()], ["port", "region"], default="none"
    )
    return df


@lru_cache(maxsize=1)
def load_voyages() -> pd.DataFrame:
    df = pd.read_csv(DATA / "voyages_2020_slim.csv", low_memory=False)
    for c in LABEL_COLS:
        if c in df:
            df[c] = df[c].astype("string").str.strip()

    df = df.rename(columns={
        "YEARAM": "year", "NATINIMP_LAB": "flag",
        "SLAXIMP": "embarked", "SLAMIMP": "disembarked",
        "MJBYPTIMP_LAB": "embark_port", "MAJBYIMP_LAB": "embark_region",
        "MJSLPTIMP_LAB": "disembark_port", "MJSELIMP_LAB": "disembark_region",
        "MJSELIMP1_LAB": "disembark_broad",
        "PTDEPIMP_LAB": "depart_port", "DEPTREGIMP_LAB": "depart_region",
        "DEPTREGIMP1_LAB": "depart_broad",
        "VYMRTRAT": "mortality_rate", "VOYAGE": "middle_passage_days",
        "TONMOD": "tonnage", "CREW1": "crew",
        "MALRAT7": "male_ratio", "CHILRAT7": "child_ratio",
        "FATE4_LAB": "outcome_owner", "FATE2_LAB": "outcome_captives",
        "RESISTANCE_LAB": "resistance", "SHIPNAME": "ship", "CAPTAINA": "captain",
        "RIG_LAB": "rig",
    })
    df["flag"] = df["flag"].fillna("Unknown")
    df["decade"] = (df["year"] // 10 * 10).astype(int)
    df["quarter_century"] = (df["year"] // 25 * 25).astype(int)
    df["period"] = pd.cut(
        df["year"],
        bins=[1500, 1600, 1650, 1700, 1750, 1800, 1850, 1867],
        labels=["1501-1600", "1601-1650", "1651-1700", "1701-1750",
                "1751-1800", "1801-1850", "1851-1866"],
        right=False,
    )
    df["deaths"] = df["embarked"] - df["disembarked"]

    df = _geocode(df, "embark_port", "embark_region", "embark", "emb")
    df = _geocode(df, "disembark_port", "disembark_region", "disembark", "dis")
    df = _geocode(df, "depart_port", "depart_region", "depart", "dep")
    df["passage_km"] = haversine_km(df.emb_lat, df.emb_lon, df.dis_lat, df.dis_lon)
    return df


def fmt(n: float) -> str:
    """12,345,678 -> '12.3 M' style string for prose."""
    if n >= 1e6:
        return f"{n / 1e6:.1f} million"
    if n >= 1e3:
        return f"{n / 1e3:,.0f} thousand"
    return f"{n:,.0f}"


def great_circle(lat1, lon1, lat2, lon2, n: int = 40):
    """Points along the great circle between two coordinates (for curved route lines)."""
    p1, l1, p2, l2 = map(np.radians, (lat1, lon1, lat2, lon2))
    d = 2 * np.arcsin(np.sqrt(np.sin((p2 - p1) / 2) ** 2 +
                              np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2))
    if d == 0:
        return [(lat1, lon1), (lat2, lon2)]
    f = np.linspace(0, 1, n)
    a = np.sin((1 - f) * d) / np.sin(d)
    b = np.sin(f * d) / np.sin(d)
    x = a * np.cos(p1) * np.cos(l1) + b * np.cos(p2) * np.cos(l2)
    y = a * np.cos(p1) * np.sin(l1) + b * np.cos(p2) * np.sin(l2)
    z = a * np.sin(p1) + b * np.sin(p2)
    lat = np.degrees(np.arctan2(z, np.sqrt(x ** 2 + y ** 2)))
    lon = np.degrees(np.arctan2(y, x))
    return list(zip(lat, lon))
