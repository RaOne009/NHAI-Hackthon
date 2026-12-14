"""
Normalization utilities for chainages, units, and engineering terminology.
Used before cross-document comparisons to ensure consistent comparison.
"""
import re
import logging
from typing import Optional, Tuple, Union

logger = logging.getLogger(__name__)


# ─── Chainage normalization ──────────────────────────────────────────────────

def parse_chainage(raw: str) -> Optional[float]:
    """
    Convert chainage strings to float meters.
    Handles: "123+456", "123.456 km", "123456 m", "Km 123/456"
    Returns meters as float, or None if unparseable.
    """
    if not raw:
        return None
    raw = raw.strip().upper().replace(",", "").replace(" ", "")

    # Pattern: 123+456 (km + m offset)
    m = re.match(r"^(\d+)\+(\d{3})$", raw)
    if m:
        return float(m.group(1)) * 1000 + float(m.group(2))

    # Pattern: Km 123/456 or KM123/456
    m = re.match(r"^KM(\d+)[/\\](\d+)$", raw)
    if m:
        return float(m.group(1)) * 1000 + float(m.group(2))

    # Pattern: 123.456 km
    m = re.match(r"^([\d.]+)\s*KM$", raw)
    if m:
        return float(m.group(1)) * 1000

    # Pattern: plain number in meters
    m = re.match(r"^([\d.]+)\s*M?$", raw)
    if m:
        val = float(m.group(1))
        # Heuristic: if < 1000 and contains decimal, treat as km
        if val < 1000 and "." in raw:
            return val * 1000
        return val

    logger.debug(f"Could not parse chainage: {raw}")
    return None


def format_chainage(meters: float) -> str:
    """Format meters back to chainage string: 123+456."""
    km = int(meters // 1000)
    m = int(meters % 1000)
    return f"{km}+{m:03d}"


def chainages_match(a: str, b: str, tolerance_m: float = 100) -> Tuple[bool, Optional[float]]:
    """
    Returns (match, difference_in_meters).
    tolerance_m: acceptable difference in meters (default 100m).
    """
    a_m = parse_chainage(a)
    b_m = parse_chainage(b)
    if a_m is None or b_m is None:
        return False, None
    diff = abs(a_m - b_m)
    return diff <= tolerance_m, diff


# ─── Unit normalization ──────────────────────────────────────────────────────

UNIT_MAP = {
    # Length
    "m": "m", "meter": "m", "metres": "m", "meters": "m",
    "km": "km", "kilometre": "km", "kilometers": "km", "kilometres": "km",
    "mm": "mm", "millimeter": "mm", "millimetre": "mm",
    "cm": "cm",
    # Area
    "sqm": "m2", "m2": "m2", "sq.m": "m2", "sq m": "m2",
    "sqkm": "km2", "km2": "km2",
    "ha": "ha", "hectare": "ha",
    # Volume
    "cum": "m3", "m3": "m3", "cu.m": "m3",
    # Mass
    "mt": "t", "ton": "t", "tonne": "t", "mt.": "t",
    "kg": "kg",
    # Currency
    "rs": "INR", "inr": "INR", "₹": "INR", "lakh": "lakh", "cr": "crore", "crore": "crore",
    # Count
    "nos": "nos", "no.": "nos", "number": "nos", "each": "nos",
    # Road
    "lane": "lane", "lanes": "lane",
}


def normalize_unit(raw: str) -> str:
    if not raw:
        return raw
    return UNIT_MAP.get(raw.lower().strip(), raw.strip())


def convert_to_base_unit(value: float, unit: str) -> Tuple[float, str]:
    """Convert to SI base unit. Returns (converted_value, base_unit)."""
    unit_norm = normalize_unit(unit)
    conversions = {
        "km": (1000, "m"),
        "mm": (0.001, "m"),
        "cm": (0.01, "m"),
        "km2": (1_000_000, "m2"),
        "ha": (10_000, "m2"),
    }
    if unit_norm in conversions:
        factor, base = conversions[unit_norm]
        return value * factor, base
    return value, unit_norm


# ─── Currency normalization ───────────────────────────────────────────────────

def parse_indian_currency(raw: str) -> Optional[float]:
    """
    Parse Indian currency strings to float INR.
    Handles: "₹ 10,50,000", "Rs 10.50 Lakh", "10.5 Crore", "1050000"
    Returns float INR, or None.
    """
    if not raw:
        return None
    raw_clean = re.sub(r"[₹Rs\.\s]", "", raw, flags=re.IGNORECASE).replace(",", "")

    multiplier = 1.0
    if re.search(r"crore", raw, re.IGNORECASE):
        multiplier = 1e7
        raw_clean = re.sub(r"crore", "", raw_clean, flags=re.IGNORECASE)
    elif re.search(r"lakh", raw, re.IGNORECASE):
        multiplier = 1e5
        raw_clean = re.sub(r"lakh", "", raw_clean, flags=re.IGNORECASE)

    raw_clean = raw_clean.strip()
    try:
        return float(raw_clean) * multiplier
    except ValueError:
        return None


# ─── Terminology normalization ───────────────────────────────────────────────

STRUCTURE_TERM_MAP = {
    "minor bridge": "minor_bridge",
    "major bridge": "major_bridge",
    "culvert": "culvert",
    "box culvert": "box_culvert",
    "pipe culvert": "pipe_culvert",
    "viaduct": "viaduct",
    "underpass": "underpass",
    "vehicular underpass": "vehicular_underpass",
    "pedestrian underpass": "pedestrian_underpass",
    "overpass": "overpass",
    "flyover": "flyover",
    "road over bridge": "road_over_bridge",
    "rob": "road_over_bridge",
    "road under bridge": "road_under_bridge",
    "rub": "road_under_bridge",
    "interchange": "interchange",
}


def normalize_structure_type(raw: str) -> str:
    if not raw:
        return raw
    lower = raw.lower().strip()
    return STRUCTURE_TERM_MAP.get(lower, lower)


def normalize_road_category(raw: str) -> str:
    mapping = {
        "nh": "National Highway",
        "national highway": "National Highway",
        "sh": "State Highway",
        "state highway": "State Highway",
        "mdr": "Major District Road",
        "odr": "Other District Road",
        "vr": "Village Road",
    }
    lower = raw.lower().strip().rstrip(".")
    return mapping.get(lower, raw.strip())
