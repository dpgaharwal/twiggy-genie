import math

from ..config import CITY_CENTRES, settings

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    d_lat = p2 - p1
    d_lng = math.radians(lng2 - lng1)
    a = math.sin(d_lat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(d_lng / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def travel_minutes(distance_km: float, speed_kmph: float | None = None) -> int:
    speed = speed_kmph or settings.travel_speed_kmph
    if speed <= 0:
        return 0
    return int(round(distance_km / speed * 60))


def delivery_eta(prep_minutes: int, distance_km: float) -> int:
    return int(prep_minutes) + travel_minutes(distance_km)


def city_centre(city: str) -> tuple[float, float]:
    return CITY_CENTRES.get(city, CITY_CENTRES["Bengaluru"])
