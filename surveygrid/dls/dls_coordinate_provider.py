import struct
import zlib
import importlib.resources
from typing import Dict, Tuple
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate
from surveygrid.latlong.latlong_corners import LatLongCorners

class DLSCoordinateProvider:
    """
    Loads compressed binary survey data for precise DLS lookups.
    Uses lazy loading to avoid memory overhead until needed.
    """
    _CACHE: Dict[int, Tuple[float, ...]] = {}
    BUFFER_SIZE = 1154

    # Constants
    SECTIONS_PER_TOWNSHIP = 36
    CORNERS_PER_SECTION = 8  # 4 corners * 2 coords (lat/lon)

    def __init__(self) -> None:
        # Defer loading until the first request
        pass

    def _load_data(self) -> None:
        if self._CACHE:
            return

        # Modern resource access using files() API (Python 3.9+)
        try:
            # Note: The package name must match the directory structure
            # We look for 'coordinates.gz' inside the 'surveygrid.dls' package
            ref = importlib.resources.files("surveygrid.dls").joinpath("coordinates.gz")
            with ref.open("rb") as f:
                raw_data = f.read()
        except (ImportError, FileNotFoundError) as e:
            # Chain the exception to preserve stack trace
            raise FileNotFoundError("Could not load 'coordinates.gz' from surveygrid.dls package") from e

        inflated = zlib.decompress(raw_data, -15)

        # Calculate number of records
        count = len(inflated) // self.BUFFER_SIZE
        view = memoryview(inflated)
        # Build locally and publish once, so other threads never see a half-filled cache.
        cache = {}

        for i in range(count):
            start = i * self.BUFFER_SIZE
            # Key is first 2 bytes (little endian short)
            chunk = view[start:start + self.BUFFER_SIZE]
            key = chunk[0] | (chunk[1] << 8)

            # Remaining is float32 array (288 floats)
            cache[key] = struct.unpack_from("<288f", chunk, 2)

        DLSCoordinateProvider._CACHE = cache

    def get_section_corners(self, section: int, township: int, rnge: int, meridian: int) -> LatLongCorners:
        # Ensure data is loaded
        if not self._CACHE:
            self._load_data()

        # Create unique key for Township lookup
        key = (meridian << 13) | (rnge << 7) | township
        data = self._CACHE.get(key)

        # Offset math: (Section-1) * 8 floats per section
        # Order in binary: SE, SW, NW, NE
        base = (section - 1) * 8

        # Missing sections are zero-padded in the data file.
        if data is None or not any(data[base:base + 8]):
            return LatLongCorners(LatLongCoordinate(), LatLongCoordinate(),
                                  LatLongCoordinate(), LatLongCoordinate())

        se = LatLongCoordinate(float(data[base]), float(data[base+1]))
        sw = LatLongCoordinate(float(data[base+2]), float(data[base+3]))
        nw = LatLongCoordinate(float(data[base+4]), float(data[base+5]))
        ne = LatLongCoordinate(float(data[base+6]), float(data[base+7]))

        return LatLongCorners(se, sw, nw, ne)