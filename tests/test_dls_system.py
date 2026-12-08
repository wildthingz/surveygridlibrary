import pytest
from surveygrid.dls.dls_system import DLSSystem

# --- Parsing Tests ---

@pytest.mark.parametrize("input_str, expected", [
    ("04-11-082-04W6", {"lsd": 4, "sec": 11, "twp": 82, "rng": 4, "mer": 6, "dir": "W"}),
    ("04-11-082-04-W6", {"lsd": 4, "sec": 11, "twp": 82, "rng": 4, "mer": 6, "dir": "W"}), # Extra dash
    ("4-11-82-4W6", {"lsd": 4, "sec": 11, "twp": 82, "rng": 4, "mer": 6, "dir": "W"}),     # No padding
])
def test_parse_valid_standard(input_str, expected):
    dls = DLSSystem()
    dls.parse(input_str)
    assert dls.legal_subdivision == expected["lsd"]
    assert dls.section == expected["sec"]
    assert dls.township == expected["twp"]
    assert dls.range_val == expected["rng"]
    assert dls.meridian == expected["mer"]
    assert dls.direction == expected["dir"]

@pytest.mark.parametrize("input_str, expected_lsd", [
    ("NE-11-082-04W6", 16),
    ("NW-11-082-04W6", 13),
    ("SE-11-082-04W6", 1),
    ("SW-11-082-04W6", 4),
])
def test_parse_quarters(input_str, expected_lsd):
    dls = DLSSystem()
    dls.parse(input_str)
    assert dls.legal_subdivision == expected_lsd

@pytest.mark.parametrize("invalid_input", [
    "99-11-082-04W6",   # Invalid LSD
    "04-99-082-04W6",   # Invalid Section
    "04-11-999-04W6",   # Invalid Township
    "04-11-082-99W6",   # Invalid Range
    "04-11-082-04W9",   # Invalid Meridian
    "04-11-082-04E6",   # Invalid Direction (E not supported)
    "GarbageString",
    "",
])
def test_parse_invalid(invalid_input):
    dls = DLSSystem()
    with pytest.raises(ValueError):
        dls.parse(invalid_input)

# --- Conversion Tests ---

def test_conversion_sanity_check():
    # Test a known location (approximate)
    # 01-01-001-01W4 is near the SE corner of Alberta (49N, 110W)
    dls = DLSSystem()
    dls.parse("01-01-001-01W4")
    coord = dls.to_latlong()

    assert coord.is_valid
    # Should be close to 49th parallel and 110th meridian
    assert 48.9 <= coord.latitude <= 49.1
    assert -110.5 <= coord.longitude <= -109.5

def test_conversion_far_north():
    # Test a location further north
    dls = DLSSystem()
    dls.parse("01-01-120-01W6") # High township
    coord = dls.to_latlong()

    assert coord.is_valid
    # Latitude increases with township
    assert coord.latitude > 58.0
def _to_latlong(s):
    dls = DLSSystem()
    dls.parse(s)
    return dls.to_latlong()

def test_readme_example_uses_survey_data():
    # LSD 4 centre: 1/8 in from the SW corner of section 11-82-4W6 in coordinates.gz
    c = _to_latlong("04-11-082-04W6")
    assert c.latitude == pytest.approx(56.08892, abs=0.0005)
    assert c.longitude == pytest.approx(-118.51938, abs=0.0005)

def test_lsd_position_in_section():
    lsd1, lsd4, lsd16 = (_to_latlong(f"{n}-11-082-04W6") for n in (1, 4, 16))
    assert lsd1.longitude > lsd4.longitude              # LSD 1 is SE, LSD 4 is SW
    assert lsd16.latitude > lsd1.latitude + 0.005       # LSD 16 is NE, ~600 m north of LSD 1
    ne = _to_latlong("NE-11-082-04W6")                  # quarter centre sits between LSDs
    assert lsd1.latitude < ne.latitude < lsd16.latitude

def test_missing_section_raises():
    # Section exists in the file as all-zero padding
    with pytest.raises(ValueError, match="not in the survey data"):
        _to_latlong("01-01-010-01W1")

def test_missing_meridian_raises_valueerror():
    with pytest.raises(ValueError):
        DLSSystem().parse("04-11-082-04-")

def test_bad_lsd_reports_lsd_error():
    with pytest.raises(ValueError, match="Legal sub division"):
        DLSSystem().parse("99-11-082-04W6")
