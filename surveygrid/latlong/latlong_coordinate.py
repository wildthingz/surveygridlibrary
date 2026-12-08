import math
from typing import Union, Optional, Tuple

class LatLongCoordinate:
    """
    Represents a point on the earth specified by Latitude and Longitude.
    Handles DMS (Degree-Minute-Second) conversions and distance calculations.
    """

    MIN_LAT = -90.0
    MAX_LAT = 90.0
    MIN_LON = -180.0
    MAX_LON = 180.0

    def __init__(self, latitude: Optional[float] = None, longitude: Optional[float] = None) -> None:
        if latitude is not None and not self.MIN_LAT <= latitude <= self.MAX_LAT:
            raise ValueError(f"Latitude {latitude} out of range")
        if longitude is not None and not self.MIN_LON <= longitude <= self.MAX_LON:
            raise ValueError(f"Longitude {longitude} out of range")
        self.latitude = latitude
        self.longitude = longitude

    @classmethod
    def from_dms(cls, lat_deg: float, lat_min: float, lat_sec: float = 0.0,
                 lon_deg: float = 0.0, lon_min: float = 0.0, lon_sec: float = 0.0) -> 'LatLongCoordinate':
        """Factory method to create a coordinate from Degrees, Minutes, Seconds."""
        lat = cls._dms_to_decimal(lat_deg, lat_min, lat_sec)
        lon = cls._dms_to_decimal(lon_deg, lon_min, lon_sec)
        return cls(lat, lon)

    @staticmethod
    def _dms_to_decimal(deg: float, minutes: float, seconds: float) -> float:
        sign = -1 if deg < 0 else 1
        return (abs(deg) + (minutes / 60.0) + (seconds / 3600.0)) * sign

    @property
    def is_valid(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    def relative_distance_to(self, other: 'LatLongCoordinate') -> float:
        """Calculates Great Circle distance (Haversine approximation) in Radians."""
        if not self.is_valid or not other.is_valid:
            return float('inf')

        lat1, lat2 = math.radians(self.latitude), math.radians(other.latitude)
        d_lat = lat2 - lat1
        d_lon = math.radians(other.longitude - self.longitude)

        a = (math.sin(d_lat / 2) ** 2 +
             math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2)
        return 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def coordinates_from_distance(self, distance_km: float, bearing_rad: float) -> 'LatLongCoordinate':
        """Calculates a new coordinate given a distance (km) and bearing (radians)."""
        if not self.is_valid:
            return LatLongCoordinate()

        R = 6371.0  # Earth Radius in km
        lat1 = math.radians(self.latitude)
        lon1 = math.radians(self.longitude)

        lat2 = math.asin(math.sin(lat1) * math.cos(distance_km / R) +
                         math.cos(lat1) * math.sin(distance_km / R) * math.cos(bearing_rad))

        lon2 = lon1 + math.atan2(math.sin(bearing_rad) * math.sin(distance_km / R) * math.cos(lat1),
                                 math.cos(distance_km / R) - math.sin(lat1) * math.sin(lat2))

        return LatLongCoordinate(math.degrees(lat2), math.degrees(lon2))

    def apply_correction(self, lat_factor: float, lon_factor: float) -> None:
        if self.is_valid:
            self.latitude /= lat_factor
            self.longitude /= lon_factor

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LatLongCoordinate):
            return NotImplemented
        if not self.is_valid or not other.is_valid:
            return False
        # Use epsilon for float comparison
        return (math.isclose(self.latitude, other.latitude, abs_tol=1e-7) and
                math.isclose(self.longitude, other.longitude, abs_tol=1e-7))

    def __str__(self) -> str:
        if self.is_valid:
            return f"{self.latitude:.5f}, {self.longitude:.5f}"
        return "Invalid Coordinate"

    def __repr__(self) -> str:
        if self.is_valid:
            return f"<LatLongCoordinate: {self.latitude:.6f}, {self.longitude:.6f}>"
        return "<LatLongCoordinate: Invalid>"