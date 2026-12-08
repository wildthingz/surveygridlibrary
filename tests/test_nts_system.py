import pytest
from surveygrid.nts.nts_system import NTSSystem

# --- Parsing Tests ---

@pytest.mark.parametrize("input_str, expected", [
    ("C 26-F/93-K-11", {"q": "C", "u": 26, "b": "F", "s": 93, "a": "K", "sh": 11}),
    ("c 26-f/93-k-11", {"q": "C", "u": 26, "b": "F", "s": 93, "a": "K", "sh": 11}), # Lowercase
    ("C26-F/93-K-11",  {"q": "C", "u": 26, "b": "F", "s": 93, "a": "K", "sh": 11}), # Tight spacing
    ("C 26 - F / 93 - K - 11", {"q": "C", "u": 26, "b": "F", "s": 93, "a": "K", "sh": 11}), # Loose spacing
])
def test_parse_valid(input_str, expected):
    nts = NTSSystem()
    nts.parse(input_str)
    assert nts.quarter == expected["q"]
    assert nts.unit == expected["u"]
    assert nts.block == expected["b"]
    assert nts.series == expected["s"]
    assert nts.area == expected["a"]
    assert nts.sheet == expected["sh"]

@pytest.mark.parametrize("invalid_input", [
    "Z 26-F/93-K-11",   # Invalid Quarter (Z)
    "C 101-F/93-K-11",  # Invalid Unit (>100)
    "C 26-Z/93-K-11",   # Invalid Block (Z)
    "C 26-F/200-K-11",  # Invalid Series (>144)
    "C 26-F/93-Z-11",   # Invalid Area (Z)
    "C 26-F/93-K-20",   # Invalid Sheet (>16)
    "C 26-F/84-K-11",   # Series in range but not in the lookup table
    "C 26-F/93-K-111",  # Trailing junk (used to parse as sheet 11)
    "NotAnNTSString",
])
def test_parse_invalid(invalid_input):
    nts = NTSSystem()
    with pytest.raises(ValueError):
        nts.parse(invalid_input)

# --- Conversion Tests ---

def test_conversion_valid():
    nts = NTSSystem()
    nts.parse("C 26-F/93-K-11")
    coord = nts.to_latlong()

    assert coord.is_valid
    # Basic sanity check for Canada coordinates
    assert 40.0 < coord.latitude < 85.0
    assert -142.0 < coord.longitude < -50.0

def test_unit_orientation():
    # Verify BC Petroleum Grid direction
    # Unit 1 is SE, Unit 10 is SW.
    # Therefore, Unit 1 should be East of Unit 10.
    nts = NTSSystem()

    nts.parse("A 1-A/93-A-1")
    u1 = nts.to_latlong()

    nts.parse("A 10-A/93-A-1")
    u10 = nts.to_latlong()

    assert u1.is_valid and u10.is_valid
    # In western hemisphere, smaller absolute longitude is East.
    # e.g. -120 is East of -121.
    assert u1.longitude > u10.longitude

def test_row_stacking():
    # Verify BC Petroleum Grid row stacking
    # NTS Grid Snakes:
    # Row 1 (1-10): East to West
    # Row 2 (11-20): West to East
    # Therefore:
    # Unit 1 (SE) is stacked with Unit 20 (SE).
    # Unit 10 (SW) is stacked with Unit 11 (SW).

    nts = NTSSystem()

    nts.parse("A 1-A/93-A-1")
    u1 = nts.to_latlong()

    nts.parse("A 20-A/93-A-1")
    u20 = nts.to_latlong()

    # Latitude should increase (Go North)
    assert u20.latitude > u1.latitude
    # Longitude should be roughly the same (Stacked)
    assert abs(u20.longitude - u1.longitude) < 0.05