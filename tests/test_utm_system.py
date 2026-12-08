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

def test_conversion_accuracy():
    # Test Case: Sydney Opera House (approx)
    # Zone 56H (South), Easting 334786, Northing 6251234
    # Expected: Lat ~ -33.8568, Lon ~ 151.2153

    utm = UTMSystem()
    utm.parse("56H 6251234 334786")
    coord = utm.to_latlong()

    assert coord.is_valid
    assert -33.9 < coord.latitude < -33.8
    assert 151.1 < coord.longitude < 151.3

def test_conversion_equator():
    # Zone 30, Equator, Central Meridian
    # Expected: Lat 0, Lon -3
    utm = UTMSystem()
    utm.parse("30N 0 500000")
    coord = utm.to_latlong()

    assert -0.01 < coord.latitude < 0.01
    assert -3.01 < coord.longitude < -2.99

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

def test_matches_pyproj():
    pyproj = pytest.importorskip("pyproj")
    lon, lat = pyproj.Transformer.from_crs("EPSG:32610", "EPSG:4326", always_xy=True).transform(499000, 5459000)
    c = _to_latlong("10U 5459000 499000")
    assert c.latitude == pytest.approx(lat, abs=1e-5)
    assert c.longitude == pytest.approx(lon, abs=1e-5)


def test_zone_60_wraps_across_antimeridian():
    # 760 km easting in zone 60 is east of 180°, i.e. about -179.02 (pyproj).
    utm = UTMSystem()
    utm.parse("60N 6000000 760000")
    coord = utm.to_latlong()
    assert abs(coord.longitude - (-179.02469)) < 1e-4
