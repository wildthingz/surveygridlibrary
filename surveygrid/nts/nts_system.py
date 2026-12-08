import re
from typing import Optional
from surveygrid.nts.nts_system_converter import NTSSystemConverter
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

def _pad(num: int, length: int) -> str:
    return str(num).zfill(length)

class NTSSystem:
    """
    BC-style National Topographic System location:
    quarter unit-block/series-area-sheet, e.g. "C 26-F/93-K-11".
    Only series in NTSSystemConverter.LAT_SERIES are supported.
    to_latlong() returns the centre of the quarter-unit.
    """

    _NTS_REGEX = re.compile(
        r"([A-D])\s*(\d{1,3})\s*-\s*([A-L])\s*/\s*(\d{2,3})\s*-\s*([A-P])\s*-\s*(\d{1,2})"
    )

    def __init__(self) -> None:
        self.quarter: str = ""
        self.unit: int = 0
        self.block: str = ""
        self.series: int = 0
        self.area: str = ""
        self.sheet: int = 0

        self.converter = NTSSystemConverter()

    def parse(self, raw_input: str) -> None:
        """Parses a standard NTS string."""
        clean_input = raw_input.upper().strip()
        match = self._NTS_REGEX.fullmatch(clean_input)

        if not match:
            # Fallback: remove all spaces and try again
            clean_input = clean_input.replace(" ", "")
            match = self._NTS_REGEX.fullmatch(clean_input)

            if not match:
                raise ValueError(f"Invalid NTS format: {raw_input}")

        self.quarter = match.group(1)
        self.unit = int(match.group(2))
        self.block = match.group(3)
        self.series = int(match.group(4))
        self.area = match.group(5)
        self.sheet = int(match.group(6))

        self._validate()

    def _validate(self) -> None:
        if not (1 <= self.unit <= 100): raise ValueError("Unit must be 1-100")
        if self.series not in NTSSystemConverter.LAT_SERIES:
            raise ValueError(f"Series must be one of {sorted(NTSSystemConverter.LAT_SERIES)}")
        if not (1 <= self.sheet <= 16): raise ValueError("Sheet must be 1-16")

    def to_latlong(self) -> LatLongCoordinate:
        return self.converter.to_latlong(self)

    def __str__(self) -> str:
        return (f"{self.quarter} {_pad(self.unit, 3)}-{self.block}/"
                f"{_pad(self.series, 3)}-{self.area}-{_pad(self.sheet, 2)}")

    def __repr__(self) -> str:
        return f"<NTSSystem: {self.__str__()}>"