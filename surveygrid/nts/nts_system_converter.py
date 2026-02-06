import math
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

class NTSSystemConverter:
    """
    Converts NTS grid coordinates to Latitude/Longitude.
    Uses lookup tables for Series/Area/Sheet offsets.
    """

    # Constants for grid sizes
    BLOCK_H = 1/12.0
    BLOCK_W = 1/8.0
    UNIT_H = BLOCK_H / 10.0
    UNIT_W = BLOCK_W / 10.0
    QUARTER_H = UNIT_H / 2.0
    QUARTER_W = UNIT_W / 2.0

    # Lookup Tables (Condensed for readability)
    LAT_SERIES = {82: 48, 83: 52, 92: 48, 93: 52, 94: 56, 102: 48, 103: 52, 104: 56, 114: 56}
    LNG_SERIES = {82: 112, 83: 112, 92: 120, 93: 120, 94: 120, 102: 128, 103: 128, 104: 128, 114: 136}

    # Maps letters A-P to lat/lng offsets
    AREA_OFFSET = {
        'A': (0,0), 'B': (0,2), 'C': (0,4), 'D': (0,6),
        'E': (1,6), 'F': (1,4), 'G': (1,2), 'H': (1,0),
        'I': (2,0), 'J': (2,2), 'K': (2,4), 'L': (2,6),
        'M': (3,6), 'N': (3,4), 'O': (3,2), 'P': (3,0)
    }

    # Maps 1-16 to (lat_step, lng_step) * multipliers
    SHEET_OFFSET = {
        1: (0,0), 2: (0,0.5), 3: (0,1), 4: (0,1.5),
        5: (0.25, 1.5), 6: (0.25, 1), 7: (0.25, 0.5), 8: (0.25, 0),
        9: (0.5, 0), 10: (0.5, 0.5), 11: (0.5, 1), 12: (0.5, 1.5),
        13: (0.75, 1.5), 14: (0.75, 1), 15: (0.75, 0.5), 16: (0.75, 0)
    }

    # Block offsets A-L
    BLOCK_OFFSET = {
        'A': (0,0), 'B': (0,1), 'C': (0,2), 'D': (0,3),
        'E': (1,3), 'F': (1,2), 'G': (1,1), 'H': (1,0),
        'I': (2,0), 'J': (2,1), 'K': (2,2), 'L': (2,3)
    }

    # Quarter offsets A-D
    QUARTER_OFFSET = {
        'A': (0,0), 'B': (0,1), 'C': (1,1), 'D': (1,0)
    }

    def to_latlong(self, nts) -> LatLongCoordinate:
        try:
            # Base Series
            lat = self.LAT_SERIES[nts.series]
            lng = self.LNG_SERIES[nts.series]

            # Area
            lat += self.AREA_OFFSET[nts.area][0]
            lng += self.AREA_OFFSET[nts.area][1]

            # Sheet
            lat += self.SHEET_OFFSET[nts.sheet][0]
            lng += self.SHEET_OFFSET[nts.sheet][1]

            # Block (Note: Block multiplier is width/height)
            b_off = self.BLOCK_OFFSET[nts.block]
            lat += b_off[0] * self.BLOCK_H
            lng += b_off[1] * self.BLOCK_W

            # Unit Calculation (10x10 grid)
            # Units are 1-100.
            # Row 0 (Bottom): 1 (East) to 10 (West)
            # Row 1: 11 (West) to 20 (East) - Snaking pattern
            row = (nts.unit - 1) // 10
            col = (nts.unit - 1) % 10

            # If row is odd (1, 3, 5...), the order reverses (West to East).
            # Since 'col' 0 represents the Easternmost column in our math
            # (because we add to longitude magnitude to go West),
            # Row 0 (1-10): Unit 1 -> col 0, Unit 10 -> col 9.
            # Row 1 (11-20): Unit 11 is above Unit 10 (West edge), so it needs col 9.
            #                Unit 20 is above Unit 1 (East edge), so it needs col 0.
            if row % 2 == 1:
                col = 9 - col

            lat += row * self.UNIT_H
            lng += col * self.UNIT_W

            # Quarter
            q_off = self.QUARTER_OFFSET[nts.quarter]
            lat += q_off[0] * self.QUARTER_H
            lng += q_off[1] * self.QUARTER_W

            # Center the point
            lat += self.QUARTER_H / 2.0
            lng += self.QUARTER_W / 2.0

            # NTS Longitudes are West, so we return negative
            return LatLongCoordinate(lat, -lng)

        except KeyError as e:
            raise ValueError(f"Invalid NTS component key: {e}")