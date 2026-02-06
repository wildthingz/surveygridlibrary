import pytest
from surveygrid.utm.utm_system import UTMSystem

# --- Parsing Tests ---

@pytest.mark.parametrize("input_str, expected", [
    ("10N 6280800 571842", {"z": 10, "h": "N", "n": 6280800, "e": 571842}),
    ("10 N 6280800 571842", {"z": 10, "h": "N", "n": 6280800, "e": 571842}),
    ("10N-6280800N-571842E", {"z": 10, "h": "N", "n": 6280800, "e": 571842}), # Explicit N/E suffix
    ("10S 1000000 500000", {"z": 10, "h": "S", "n": 1000000, "e": 500000}),   # Southern Hemisphere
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
    "10X 500000 500000", # Invalid Hemisphere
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
    utm.parse("56S 6251234 334786")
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