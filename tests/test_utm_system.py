import pytest
from surveygrid.utm.utm_system import UTMSystem

# --- Parsing Tests ---

@pytest.mark.parametrize("input_str, expected", [
    ("10N 6280800 571842", {"z": 10, "h": "N", "n": 6280800, "e": 571842}),
    ("10 N 6280800 571842", {"z": 10, "h": "N", "n": 6280800, "e": 571842}),
    ("10N-6280800N-571842E", {"z": 10, "h": "N", "n": 6280800, "e": 571842}), # Explicit N/E suffix
    ("10S 1000000 500000", {"z": 10, "h": "S", "n": 1000000, "e": 500000}),   # Band S (northern)
    ("10U 5459000 499000", {"z": 10, "h": "U", "n": 5459000, "e": 499000}),   # Canadian band
])
def test_parse_valid(input_str, expected):
    utm = UTMSystem()
    utm.parse(input_str)
    assert utm.zone == expected["z"]
    assert utm.hemisphere == expected["h"]
    assert utm.northing == expected["n"]
    assert utm.easting == expected["e"]

@pytest.mark.parametrize("invalid_input", [
    "61N 500000 500000", # Invalid Zone (>60)
    "0N 500000 500000",  # Invalid Zone (<1)
    "10Y 500000 500000", # Invalid band letter
    "10I 500000 500000", # I is not a band
    "10N 500000",        # Missing Coordinate
    "Garbage",
])
def test_parse_invalid(invalid_input):
    utm = UTMSystem()
    with pytest.raises(ValueError):
        utm.parse(invalid_input)

# --- Conversion Tests ---

def _to_latlong(s):
    utm = UTMSystem()
    utm.parse(s)
    return utm.to_latlong()

def test_band_s_is_northern():
    # Band S is 32-40N (California), not "south"
    assert _to_latlong("10S 4000000 500000").latitude == pytest.approx(36.1447, abs=1e-3)

def test_out_of_range_raises():
    with pytest.raises(ValueError, match="out of range"):
        _to_latlong("10N 99999999 500000")

def test_str_round_trips():
    utm = UTMSystem()
    utm.parse("10U 5459000 499000")
    again = UTMSystem()
    again.parse(str(utm))  # str() writes easting first, marked with E
    assert (again.zone, again.hemisphere, again.northing, again.easting) == (10, "U", 5459000, 499000)
    assert repr(utm) == "<UTMSystem: 10U 499000E 5459000N>"

# --- Agreement with pyproj (the reference implementation) ---

BANDS = "CDEFGHJKLMNPQRSTUVWX"  # 8 degrees each from 80S; X runs to 84N
LATS = (-45, -10, 0.5, 42, 49, 56, 62, 70, 76, 83.9)
# Measured worst case: 0.22 m at the zone edge (3 degrees off the central meridian),
# 0.47 m at 3.5 degrees (the overlap past the antimeridian). Truncated Snyder series.
IN_ZONE_TOL_M = 0.25
OVERLAP_TOL_M = 0.5


def _worst_error_m(zone, dlons):
    pyproj = pytest.importorskip("pyproj")
    geod = pyproj.Geod(ellps="WGS84")
    central = -183 + 6 * zone
    worst = (-1.0, None)
    for lat in LATS:
        to_utm = pyproj.Transformer.from_crs(
            "EPSG:4326", f"EPSG:{(32600 if lat >= 0 else 32700) + zone}", always_xy=True)
        for dlon in dlons:
            lon = central + dlon
            easting, northing = to_utm.transform(lon, lat)
            band = BANDS[min(int((lat + 80) // 8), 19)]
            c = _to_latlong(f"{zone}{band} {northing:.3f} {easting:.3f}")
            err = geod.inv(lon, lat, c.longitude, c.latitude)[2]
            worst = max(worst, (err, (lat, lon, c.latitude, c.longitude)))
    return worst


@pytest.mark.parametrize("zone", list(range(7, 23)) + [1, 60])
def test_matches_pyproj_in_zone(zone):
    err, where = _worst_error_m(zone, (0, 0.1, -0.1, 1.5, -1.5, 2.9, -2.9, 3, -3))
    assert err < IN_ZONE_TOL_M, where


@pytest.mark.parametrize("zone, dlon", [(1, -3.5), (60, 3.5)])
def test_matches_pyproj_across_antimeridian(zone, dlon):
    # Zone 1 west of its edge is east of 180 (lon ~ +179.5); zone 60 past its edge is ~ -179.5.
    err, (_, _, _, lon) = _worst_error_m(zone, (dlon,))
    assert err < OVERLAP_TOL_M
    assert -180 <= lon <= 180 and (lon > 0) == (zone == 1)
