"""Delivery area checks, distance, fee and ETA."""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@lru_cache(maxsize=1)
def _urlabari_rings():
    path = Path(__file__).resolve().parents[1] / "data" / "urlabari_boundary.geojson"
    with path.open("r", encoding="utf-8") as handle:
        feature = json.load(handle)
    geometry = feature["geometry"]
    if geometry["type"] == "Polygon":
        return geometry["coordinates"]
    if geometry["type"] == "MultiPolygon":
        return [ring for polygon in geometry["coordinates"] for ring in polygon]
    raise ValueError("Unsupported Urlabari boundary geometry")


def is_inside_urlabari(lat: float | None, lng: float | None) -> bool:
    """Return whether a GPS point falls inside the Urlabari Municipality polygon."""
    if lat is None or lng is None:
        return False
    try:
        latitude, longitude = float(lat), float(lng)
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return False
        rings = _urlabari_rings()
    except (TypeError, ValueError, OSError, KeyError, json.JSONDecodeError):
        # Fail closed: do not accept a delivery if the official boundary cannot load.
        return False

    def in_ring(ring):
        inside = False
        j = len(ring) - 1
        for i, point in enumerate(ring):
            xi, yi = float(point[0]), float(point[1])
            xj, yj = float(ring[j][0]), float(ring[j][1])
            if ((yi > latitude) != (yj > latitude)) and (
                longitude < (xj - xi) * (latitude - yi) / ((yj - yi) or 1e-15) + xi
            ):
                inside = not inside
            j = i
        return inside

    return any(in_ring(ring) for ring in rings)


def is_within_delivery_area(
    customer_lat: float | None,
    customer_lng: float | None,
    *,
    center_lat: float | None,
    center_lng: float | None,
    radius_km: float,
) -> tuple[bool, float | None]:
    if customer_lat is None or customer_lng is None:
        return False, None
    if center_lat is None or center_lng is None:
        return is_inside_urlabari(customer_lat, customer_lng), None
    dist = haversine_km(center_lat, center_lng, customer_lat, customer_lng)
    return is_inside_urlabari(customer_lat, customer_lng), dist


VEHICLE_SPEED_KMH = {"cycle": 12, "bike": 25, "scooter": 22, "car": 20}


def estimate_eta_minutes(distance_km: float | None, vehicle_type: str | None = None, prep_minutes: int = 20) -> int | None:
    if distance_km is None:
        return None
    speed = VEHICLE_SPEED_KMH.get((vehicle_type or "bike").lower(), 22)
    if speed <= 0:
        speed = 20
    return max(15, int(round(prep_minutes + (float(distance_km) / speed) * 60)))


def calculate_delivery_fee_paisa(
    distance_km: float | None,
    *,
    base_paisa: int = 0,
    per_km_paisa: int = 0,
    free_within_km: float = 0,
) -> int:
    """Megha Hotel policy: free within 5 km; NPR 100 beyond 5 km."""
    if distance_km is None:
        return 0
    return 0 if float(distance_km) <= 5.0 else 10000
