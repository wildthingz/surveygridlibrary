import math
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate
from surveygrid.constants import (
    EQUATORIAL_RADIUS_M, ECCENTRICITY, E_PRIME_SQUARED,
    UTM_SCALE_FACTOR_K0, UTM_FALSE_EASTING, UTM_FALSE_NORTHING_S
)

class UTMSystemConverter:

    def to_latlong(self, utm) -> LatLongCoordinate:
        northing = float(utm.northing)
        easting = float(utm.easting)

        # Bands C-M are southern: northing is measured from a 10,000 km false northing.
        south = utm.hemisphere < "N"
        if south:
            northing = UTM_FALSE_NORTHING_S - northing

        x = easting - UTM_FALSE_EASTING
        y = northing

        a = EQUATORIAL_RADIUS_M
        e = ECCENTRICITY
        e1sq = E_PRIME_SQUARED
        k0 = UTM_SCALE_FACTOR_K0

        M = y / k0
        mu = M / (a * (1 - e**2/4 - 3*e**4/64 - 5*e**6/256))

        e1 = (1 - math.sqrt(1 - e**2)) / (1 + math.sqrt(1 - e**2))

        J1 = (3*e1/2 - 27*e1**3/32)
        J2 = (21*e1**2/16 - 55*e1**4/32)
        J3 = (151*e1**3/96)

        phi1 = mu + J1*math.sin(2*mu) + J2*math.sin(4*mu) + J3*math.sin(6*mu)

        N1 = a / math.sqrt(1 - e**2 * math.sin(phi1)**2)
        R1 = a * (1 - e**2) / (1 - e**2 * math.sin(phi1)**2)**1.5
        D = x / (N1 * k0)

        phi = phi1 - (N1 * math.tan(phi1) / R1) * (D**2/2 - (5 + 3*math.tan(phi1)**2 + 10*e1sq*math.cos(phi1)**2 - 4*e1sq**2*math.cos(phi1)**4 - 9*e1sq)*D**4/24)
        lon_offset = (D - (1 + 2*math.tan(phi1)**2 + e1sq*math.cos(phi1)**2)*D**3/6) / math.cos(phi1)

        lat_deg = math.degrees(phi)

        # Correct latitude sign for Southern Hemisphere
        if south:
            lat_deg = -lat_deg

        central_lon = -183.0 + (6.0 * utm.zone)
        lon_deg = (central_lon + math.degrees(lon_offset) + 180.0) % 360.0 - 180.0  # wrap across the antimeridian (zones 1 and 60)

        return LatLongCoordinate(lat_deg, lon_deg)