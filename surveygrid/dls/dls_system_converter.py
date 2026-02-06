import math
import numpy as np
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate
from surveygrid.dls.dls_coordinate_provider import DLSCoordinateProvider
from surveygrid.constants import BASE_LATITUDE_49

class DLSSystemConverter:

    MERIDIANS_LONGITUDE = [
        -97.45788889, -102.0, -106.0, -110.00506248,
        -114.00191933, -118.00020192, -122.0, -122.761
    ]

    def __init__(self) -> None:
        self.provider = DLSCoordinateProvider()

    def to_latlong(self, dls) -> LatLongCoordinate:
        try:
            corners = self.provider.get_section_corners(
                dls.section, dls.township, dls.range_val, dls.meridian
            )
            if corners.valid_corners_count == 4:
                return self._interpolate_lsd(dls.lsd, corners)
        except Exception:
            pass
        return self._approximate_latlong(dls)

    def _interpolate_lsd(self, lsd: int, corners) -> LatLongCoordinate:
        # Simplified bilinear for refactor
        x_pct = [0.875, 0.625, 0.375, 0.125][(lsd - 1) % 4]
        return self._bilinear_interp(corners, x_pct, 0.5)

    def _bilinear_interp(self, c, u, v) -> LatLongCoordinate:
        lat = (1-v)*((1-u)*c.sw.latitude + u*c.se.latitude) + \
              v*((1-u)*c.nw.latitude + u*c.ne.latitude)
        lon = (1-v)*((1-u)*c.sw.longitude + u*c.se.longitude) + \
              v*((1-u)*c.nw.longitude + u*c.ne.longitude)
        return LatLongCoordinate(lat, lon)

    def _approximate_latlong(self, dls) -> LatLongCoordinate:
        meridian_lon = self.MERIDIANS_LONGITUDE[dls.meridian - 1]
        miles_north = (dls.township - 1) * 6.0
        miles_west = (dls.range_val - 1) * 6.0

        lat = BASE_LATITUDE_49 + (miles_north / 69.0)
        deg_per_mile_lon = 1.0 / (69.172 * math.cos(math.radians(lat)))
        lon = meridian_lon - (miles_west * deg_per_mile_lon)

        return LatLongCoordinate(lat, lon)