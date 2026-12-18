"""
Real Scientific Data Fetcher (Zero API Key Required):
1. ISRIC SoilGrids v2.0 REST API (https://rest.isric.org/soilgrids/v2.0/properties/query)
   for real soil pH, clay %, sand %, and baseline SOC (g/kg).
2. NASA POWER Climatology API (https://power.larc.nasa.gov/api/temporal/climatology/point)
   for real annual rainfall (mm) and mean air temperature (°C).
"""

from __future__ import annotations

from typing import Any

import httpx


def fetch_soilgrids_point(lon: float, lat: float, timeout_s: float = 20.0) -> dict[str, float]:
    """
    Query ISRIC SoilGrids v2.0 for 0-5cm/5-15cm topsoil properties at (lon, lat).
    Returns converted values in standard units:
      - soil_ph (pH)
      - clay_pct (%)
      - sand_pct (%)
      - baseline_soc_g_kg (g/kg)
    """
    url = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    params = {
        "lon": round(lon, 5),
        "lat": round(lat, 5),
        "property": ["phh2o", "clay", "sand", "soc"],
        "depth": "0-5cm",
        "value": "mean",
    }
    resp = httpx.get(url, params=params, timeout=timeout_s)
    resp.raise_for_status()
    layers = resp.json().get("properties", {}).get("layers", [])

    parsed: dict[str, float] = {}
    for layer in layers:
        name = layer.get("name")
        d_factor = float(layer.get("unit_measure", {}).get("d_factor") or 1.0)
        depths = layer.get("depths", [])
        if not depths:
            continue
        raw_val = depths[0].get("values", {}).get("mean")
        if raw_val is None:
            continue
        val = float(raw_val) / d_factor
        if name == "phh2o":
            parsed["soil_ph"] = round(val, 2)
        elif name == "clay":
            # SoilGrids clay target_units is g/kg -> divide by 10 for %
            parsed["clay_pct"] = round(val / 10.0, 1)
        elif name == "sand":
            parsed["sand_pct"] = round(val / 10.0, 1)
        elif name == "soc":
            parsed["baseline_soc_g_kg"] = round(val, 2)
    return parsed


def fetch_nasa_power_climate(lon: float, lat: float, timeout_s: float = 12.0) -> dict[str, float]:
    """
    Query NASA POWER Agroclimatology API for annual precipitation (mm) and mean temp (°C).
    """
    url = "https://power.larc.nasa.gov/api/temporal/climatology/point"
    params = {
        "parameters": "PRECTOTCORR,T2M",
        "community": "AG",
        "longitude": round(lon, 5),
        "latitude": round(lat, 5),
        "format": "JSON",
    }
    resp = httpx.get(url, params=params, timeout=timeout_s)
    resp.raise_for_status()
    param_data = resp.json().get("properties", {}).get("parameter", {})

    precip_ann = param_data.get("PRECTOTCORR", {}).get("ANN")
    t2m_ann = param_data.get("T2M", {}).get("ANN")

    out: dict[str, float] = {}
    if precip_ann is not None:
        out["annual_rainfall_mm"] = round(float(precip_ann) * 365.0, 0)
    if t2m_ann is not None:
        out["mean_temp_c"] = round(float(t2m_ann), 1)
    return out


def fetch_real_site_baselines(lon: float, lat: float) -> dict[str, Any]:
    """Fetch combined ISRIC SoilGrids + NASA POWER baseline with graceful fallback."""
    result: dict[str, Any] = {"sources": []}
    try:
        sg = fetch_soilgrids_point(lon, lat)
        if sg:
            result.update(sg)
            result["sources"].append("ISRIC SoilGrids v2.0")
    except Exception:
        pass

    try:
        npower = fetch_nasa_power_climate(lon, lat)
        if npower:
            result.update(npower)
            result["sources"].append("NASA POWER Agroclimatology")
    except Exception:
        pass

    return result
