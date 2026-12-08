from surveygrid.latlong.latlong_coordinate import LatLongCoordinate
from surveygrid.dls.dls_coordinate_provider import DLSCoordinateProvider

class DLSSystemConverter:

    # LSD -> (column from west, row from south) in the 4x4 section grid; numbering snakes.
    LSD_GRID = {
        1: (3, 0), 2: (2, 0), 3: (1, 0), 4: (0, 0),
        5: (0, 1), 6: (1, 1), 7: (2, 1), 8: (3, 1),
        9: (3, 2), 10: (2, 2), 11: (1, 2), 12: (0, 2),
        13: (0, 3), 14: (1, 3), 15: (2, 3), 16: (3, 3),
    }
    # Quarter -> (u, v) of its centre, u from west, v from south.
    QUARTER_UV = {"SW": (0.25, 0.25), "SE": (0.75, 0.25), "NW": (0.25, 0.75), "NE": (0.75, 0.75)}

    def __init__(self) -> None:
        self.provider = DLSCoordinateProvider()

    def to_latlong(self, dls) -> LatLongCoordinate:
        corners = self.provider.get_section_corners(
            dls.section, dls.township, dls.range_val, dls.meridian
        )
        if corners.valid_corners_count != 4:
            raise ValueError(f"{dls} is not in the survey data")
        if dls.quarter_only:
            u, v = self.QUARTER_UV[dls.quarter]
        else:
            col, row = self.LSD_GRID[dls.legal_subdivision]
            u, v = (col + 0.5) / 4, (row + 0.5) / 4
        return self._bilinear_interp(corners, u, v)

    def _bilinear_interp(self, c, u, v) -> LatLongCoordinate:
        lat = (1-v)*((1-u)*c.sw.latitude + u*c.se.latitude) + \
              v*((1-u)*c.nw.latitude + u*c.ne.latitude)
        lon = (1-v)*((1-u)*c.sw.longitude + u*c.se.longitude) + \
              v*((1-u)*c.nw.longitude + u*c.ne.longitude)
        return LatLongCoordinate(lat, lon)
