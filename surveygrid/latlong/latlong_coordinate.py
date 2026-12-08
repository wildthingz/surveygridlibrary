import math
from typing import Optional

class LatLongCoordinate:
    """
    A point in decimal degrees, e.g. LatLongCoordinate(56.0889, -118.5194).
    Raises ValueError if latitude is outside -90..90 or longitude outside -180..180.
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

    @property
    def is_valid(self) -> bool:
        return self.latitude is not None and self.longitude is not None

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