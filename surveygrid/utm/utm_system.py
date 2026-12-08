import re
from typing import Optional
from surveygrid.utm.utm_system_converter import UTMSystemConverter
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

class UTMSystem:
    """
    Universal Transverse Mercator (UTM) coordinate.
    Format: ZoneBand Northing Easting, e.g. "10U 5459000 499000";
    N/E suffixes ("10U 499000E 5459000N") override the order.

    The letter is a latitude band (C-X, no I/O): C-M are southern, N-X northern.
    So "10S" is band S (32-40N, northern), not "south"; Sydney is "56H".
    """

    # Regex handles:
    # Group 1: Zone (1-60)
    # Group 2: Latitude band letter (C-X, no I/O)
    # Group 3: First Coordinate (with optional N/E/S/W suffix)
    # Group 4: Second Coordinate (with optional N/E/S/W suffix)
    # Changed \s* to \s+ between groups to enforce separation and prevent splitting single numbers
    _UTM_REGEX = re.compile(
        r"^\s*(\d{1,2})\s*([C-HJ-NP-X])\s+(\d+(?:\.\d+)?[NESW]?)\s+(\d+(?:\.\d+)?[NESW]?)\s*$",
        re.IGNORECASE
    )

    def __init__(self) -> None:
        self.zone: int = 0
        self.hemisphere: str = "N"  # latitude band letter C-X
        self.northing: float = 0.0
        self.easting: float = 0.0
        self.converter = UTMSystemConverter()

    def parse(self, raw_input: str) -> None:
        """Parses UTM string."""
        clean = raw_input.upper().replace(";", " ").replace(",", " ").replace("-", " ").strip()

        # 1. Regex Match
        match = self._UTM_REGEX.match(clean)

        # 2. Fallback: Try handling "10 N ..." vs "10N ..." if regex failed on space
        if not match:
            # Try collapsing the first space if it exists "10 N" -> "10N"
            collapsed = re.sub(r"^(\d{1,2})\s+([C-HJ-NP-X])", r"\1\2", clean)
            match = self._UTM_REGEX.match(collapsed)

        if not match:
            raise ValueError("Invalid UTM format. Expected: Zone+Band(C-X) Northing Easting")

        self.zone = int(match.group(1))
        self.hemisphere = match.group(2)

        raw_val_1 = match.group(3)
        raw_val_2 = match.group(4)

        if not (1 <= self.zone <= 60):
            raise ValueError("Zone must be 1-60")

        # 3. Coordinate Assignment
        val_1 = self._parse_metric(raw_val_1)
        val_2 = self._parse_metric(raw_val_2)

        # Heuristic: If one is explicitly marked E/N, obey it.
        # Otherwise, assume standard Northing then Easting order (N, E) based on Docstring format.
        is_explicit = False
        if 'E' in raw_val_1 or 'N' in raw_val_2:
            self.easting = val_1
            self.northing = val_2
            is_explicit = True
        elif 'N' in raw_val_1 or 'E' in raw_val_2:
            self.northing = val_1
            self.easting = val_2
            is_explicit = True

        if not is_explicit:
            # Standard convention for this library: Northing, Easting
            # (Note: Standard map convention is often Easting, Northing, but this lib uses N, E)
            self.northing = val_1
            self.easting = val_2

    def _parse_metric(self, s: str) -> float:
        return float(s.strip('NESW'))

    def to_latlong(self) -> LatLongCoordinate:
        return self.converter.to_latlong(self)

    def __str__(self) -> str:
        return f"{self.zone:02d}{self.hemisphere} {self.easting:.0f}E {self.northing:.0f}N"

    def __repr__(self) -> str:
        return f"<UTMSystem: {self.__str__()}>"