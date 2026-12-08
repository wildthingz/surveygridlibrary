from typing import Union
from surveygrid.dls.dls_system_converter import DLSSystemConverter
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

class DLSSystem:
    """
    Represents a single Dominion Land Survey (DLS) location.

    Attributes:
        legal_subdivision (int): 1-16
        section (int): 1-36
        township (int): 1-127
        range_val (int): 1-34
        meridian (int): 1-6
        direction (str): 'W' or 'E'
    """
    def __init__(self) -> None:
        self.legal_subdivision: int = 0
        self.section: int = 0
        self.township: int = 0
        self.range_val: int = 0
        self.meridian: int = 0
        self.direction: str = ""
        self.quarter: str = ""
        self.quarter_only: bool = False  # True when input gave a quarter (NE...) rather than an LSD

        self.converter = DLSSystemConverter()

    def parse(self, input_str: str) -> None:
        """Parses a DLS string (e.g. '04-11-082-04W6')."""
        self._parse_single(input_str)

    def to_latlong(self) -> LatLongCoordinate:
        """Converts the current stored location to Lat/Long."""
        return self.converter.to_latlong(self)

    def __str__(self) -> str:
        return self._get_single(format=2)

    def __repr__(self) -> str:
        return f"<DLSSystem: {self.__str__()}>"

    # --- Internal Logic ---

    def _parse_single(self, input_str: str) -> None:
        # Normalize: "04-11-082-04 W6M" -> "04-11-082-04W6"
        clean = input_str.upper().replace(" ", "").replace("M", "")

        # Ensure dash before meridian: "04W6" -> "04-W6"
        if '-' not in clean[-3:]:
            clean = clean[:-2] + "-" + clean[-2:]

        parts = clean.split("-")
        if len(parts) != 5:
            raise ValueError(f"Invalid DLS format: {input_str}")

        # 1. LSD or Quarter
        quarter_only = not parts[0].isdigit()
        if quarter_only:
            # Handle "NW", "SE", etc.
            quarter = parts[0]
            legal_subdivision = self._quarter_to_lsd(quarter)
        else:
            legal_subdivision = int(parts[0])
            if not 1 <= legal_subdivision <= 16:
                raise ValueError("Legal sub division must be in the range 1-16")
            quarter = self.quarter_switch(legal_subdivision)

        # 2. Geometry
        section = int(parts[1])
        township = int(parts[2])
        range_val = int(parts[3])

        # 3. Meridian
        meridian_part = parts[4]
        if len(meridian_part) < 2:
            raise ValueError(f"Invalid DLS meridian: {input_str}")
        direction = meridian_part[0]
        meridian = int(meridian_part[1:])

        self._validate_components(section, township, range_val, meridian, direction)

        self.legal_subdivision = legal_subdivision
        self.section = section
        self.township = township
        self.range_val = range_val
        self.meridian = meridian
        self.quarter = quarter
        self.quarter_only = quarter_only
        self.direction = direction

    def _validate_components(self, sec, twp, rng, mer, direction):
        if not 1 <= sec <= 36: raise ValueError("Section must be 1-36")
        if not 1 <= twp <= 127: raise ValueError("Township must be 1-127")
        if not 1 <= rng <= 34: raise ValueError("Range must be 1-34")
        if not 1 <= mer <= 6: raise ValueError("Meridian must be 1-6")
        if direction == 'E': raise ValueError("East Meridian is not supported.")
        if direction != 'W': raise ValueError("Direction must be 'W'")

    def _get_single(self, format: int = 2) -> str:
        if format == 1:
            return "{0:2s}-{1:2s}-{2:3s}-{3:2s}-{4:1s}{5:1s}".format(
                self._pad(self.legal_subdivision, 2),
                self._pad(self.section, 2),
                self._pad(self.township, 3),
                self._pad(self.range_val, 2),
                self.direction,
                str(self.meridian)
            )
        return (f"{self.legal_subdivision}-{self.section}-{self.township}-"
                f"{self.range_val}-{self.direction}{self.meridian}")

    @staticmethod
    def _pad(num: int, length: int) -> str:
        return str(num).zfill(length)

    @staticmethod
    def quarter_switch(legal_subdivision: int) -> str:
        mapping = {
            1: "SE", 2: "SE", 7: "SE", 8: "SE",
            3: "SW", 4: "SW", 5: "SW", 6: "SW",
            9: "NE", 10: "NE", 15: "NE", 16: "NE",
            11: "NW", 12: "NW", 13: "NW", 14: "NW"
        }
        return mapping.get(legal_subdivision, "")

    @staticmethod
    def _quarter_to_lsd(quarter: str) -> int:
        mapping = {"SE": 1, "SW": 4, "NW": 13, "NE": 16}
        if quarter not in mapping:
            raise ValueError("Quarter must be either SE, NE, NW or SW.")
        return mapping[quarter]