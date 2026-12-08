import re
from typing import Iterable, Iterator, NamedTuple, Optional

from surveygrid.dls.dls_system import DLSSystem
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate
from surveygrid.nts.nts_system import NTSSystem
from surveygrid.utm.utm_system import UTMSystem

SYSTEMS = {"DLS": DLSSystem, "NTS": NTSSystem, "UTM": UTMSystem}

# Loose shape checks, only to pick a parser; the parser does the real validation.
_SHAPES = {
    "DLS": re.compile(r"^\w{1,2}\s*-.*[WE]\s*\d\s*M?$", re.I),   # 04-11-082-04W6, NE-11-082-04 W6M
    "NTS": re.compile(r"^[A-D]\s*\d{1,3}\s*-.*/", re.I),         # C 26-F/93-K-11
    "UTM": re.compile(r"^\d{1,2}\s*[A-Z]\s+\d", re.I),            # 10U 5459000 499000
}


class Result(NamedTuple):
    input: str
    system: Optional[str]      # "DLS", "NTS" or "UTM"; None if it could not be detected
    latitude: Optional[float]
    longitude: Optional[float]
    error: Optional[str]       # None when the row converted


def detect(ref: str) -> str:
    """Return "DLS", "NTS" or "UTM" for ref, e.g. detect("10U 5459000 499000") == "UTM".

    ValueError if no system or more than one matches.
    """
    ref = ref.strip()
    matches = [name for name, shape in _SHAPES.items() if shape.search(ref)]
    if len(matches) != 1:
        raise ValueError(f"Cannot tell the system of {ref!r} (candidates: {', '.join(matches) or 'none'})")
    return matches[0]


def convert(ref: str, system: Optional[str] = None) -> LatLongCoordinate:
    """Convert one survey reference to a LatLongCoordinate, e.g. convert("04-11-082-04W6").

    system is "dls", "nts" or "utm" (any case). When None, it is detected from
    the string; detection raises ValueError if zero or several systems match.
    Raises ValueError for bad input or a location that cannot be converted.
    """
    ref = ref.strip()
    if not ref:
        raise ValueError("empty reference")
    name = system.upper() if system else detect(ref)
    if name not in SYSTEMS:
        raise ValueError(f"Unknown system {system!r}: use dls, nts or utm")
    obj = SYSTEMS[name]()  # cheap: the DLS survey data is cached at class level
    obj.parse(ref)
    return obj.to_latlong()


def convert_many(refs: Iterable[str], system: Optional[str] = None) -> Iterator[Result]:
    """Convert many references lazily, yielding one Result per input, in order.
    Example: convert_many(["04-11-082-04W6", "C 26-F/93-K-11"]).

    A bad row never stops the batch: its Result has error set and
    latitude/longitude None. Whitespace around each reference is ignored; a
    blank reference gives an "empty reference" error (so rows stay aligned).
    system works as in convert(); None means detect per row.
    """
    for ref in refs:
        ref, detected = ref.strip(), None
        try:
            if not ref:
                raise ValueError("empty reference")
            detected = system.upper() if system else detect(ref)
            coord = convert(ref, detected)
            yield Result(ref, detected, coord.latitude, coord.longitude, None)
        except ValueError as e:
            yield Result(ref, detected, None, None, str(e))
