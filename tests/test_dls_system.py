import pytest
from surveygrid.dls.dls_system import DLSSystem
from surveygrid.dls.dls_coordinate_provider import DLSCoordinateProvider
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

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

@pytest.mark.parametrize("input_str", [
    " 04-11-082-04W6 ",     # surrounding whitespace
    "04 - 11 - 082 - 04 W6",
    "04-11-082-04W6M",      # trailing M (W6M = west of the 6th meridian)
    "04-11-082-04 W6M",
    "04-11-082-04w6",       # lowercase
])
def test_parse_normalises(input_str):
    dls = DLSSystem()
    dls.parse(input_str)
    assert (dls.legal_subdivision, dls.section, dls.township, dls.range_val, dls.direction, dls.meridian) \
        == (4, 11, 82, 4, "W", 6)

def test_parse_lowercase_quarter():
    dls = DLSSystem()
    dls.parse("ne-11-082-04w6")
    assert (dls.quarter, dls.quarter_only, dls.legal_subdivision) == ("NE", True, 16)

@pytest.mark.parametrize("invalid_input, message", [
    ("99-11-082-04W6", "Legal sub division must be in the range 1-16"),
    ("00-11-082-04W6", "Legal sub division must be in the range 1-16"),
    ("XX-11-082-04W6", "Quarter must be either"),
    ("04-00-082-04W6", "Section must be 1-36"),
    ("04-37-082-04W6", "Section must be 1-36"),
    ("04-11-000-04W6", "Township must be 1-127"),
    ("04-11-128-04W6", "Township must be 1-127"),
    ("04-11-082-35W6", "Range must be 1-34"),
    ("04-11-082-04W7", "Meridian must be 1-6"),
    ("04-11-082-04E6", "East Meridian is not supported"),
    ("04-11-082-04X6", "Direction must be 'W'"),
    ("04-11-082-04-", "Invalid DLS meridian"),
    ("04-11-082W6", "Invalid DLS format"),
    ("GarbageString", "Invalid DLS format"),
    ("", "Invalid DLS format"),
])
def test_parse_invalid(invalid_input, message):
    with pytest.raises(ValueError, match=message):
        DLSSystem().parse(invalid_input)

def test_str_round_trips():
    dls = DLSSystem()
    dls.parse("04-11-082-04W6")
    again = DLSSystem()
    again.parse(str(dls))
    assert str(again) == str(dls) == "4-11-82-4-W6"
    assert repr(dls) == "<DLSSystem: 4-11-82-4-W6>"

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

def test_missing_township_raises():
    # 127-34W6 is a valid reference but outside the surveyed area
    with pytest.raises(ValueError, match="not in the survey data"):
        _to_latlong("01-01-127-34W6")

# --- Geometry checks against the section corners in coordinates.gz ---

TWP = "082-04W6"

def _snake(i, width):
    """(row from south, column from east) of the i-th cell (0-based) of a boustrophedon grid
    numbered from the SE corner westwards, as DLS sections and LSDs are."""
    row, col = divmod(i, width)
    return row, (col if row % 2 == 0 else width - 1 - col)

def _corners(section):
    return DLSCoordinateProvider().get_section_corners(section, 82, 4, 6)

def _assert_snake_order(points, width):
    """Every point in a higher row is north, every point in a more western column is west."""
    for a, pa in points.items():
        for b, pb in points.items():
            (ra, ca), (rb, cb) = _snake(a - 1, width), _snake(b - 1, width)
            if ra > rb:
                assert pa.latitude > pb.latitude, (a, b)
            if ca > cb:
                assert pa.longitude < pb.longitude, (a, b)

@pytest.mark.parametrize("lsd", range(1, 17))
def test_lsd_inside_section_and_quarter(lsd):
    c = _corners(11)
    p = _to_latlong(f"{lsd}-11-{TWP}")
    lats = [k.latitude for k in c.corners]
    lons = [k.longitude for k in c.corners]
    assert min(lats) < p.latitude < max(lats)
    assert min(lons) < p.longitude < max(lons)
    centre_lat, centre_lon = sum(lats) / 4, sum(lons) / 4
    quarter = ("N" if p.latitude > centre_lat else "S") + ("E" if p.longitude > centre_lon else "W")
    assert quarter == DLSSystem.quarter_switch(lsd)

def test_lsd_snake_numbering():
    pts = {n: _to_latlong(f"{n}-11-{TWP}") for n in range(1, 17)}
    _assert_snake_order(pts, 4)
    # the named cases, spelled out
    assert pts[4].longitude < pts[1].longitude and pts[4].latitude == pytest.approx(pts[1].latitude, abs=1e-4)
    assert pts[5].latitude > pts[4].latitude and pts[5].longitude == pytest.approx(pts[4].longitude, abs=1e-4)
    assert pts[13].latitude > pts[1].latitude and pts[13].longitude < pts[1].longitude

@pytest.mark.parametrize("quarter", ["NE", "NW", "SE", "SW"])
def test_quarter_input_is_quarter_centre(quarter):
    # Bilinear interpolation: the quarter centre is the mean of its four LSD centres.
    lsds = [_to_latlong(f"{n}-11-{TWP}") for n in range(1, 17) if DLSSystem.quarter_switch(n) == quarter]
    q = _to_latlong(f"{quarter}-11-{TWP}")
    assert q.latitude == pytest.approx(sum(p.latitude for p in lsds) / 4, abs=1e-9)
    assert q.longitude == pytest.approx(sum(p.longitude for p in lsds) / 4, abs=1e-9)

def test_section_snake_numbering():
    centres = {}
    for s in range(1, 37):
        c = list(_corners(s).corners)
        centres[s] = LatLongCoordinate(sum(k.latitude for k in c) / 4, sum(k.longitude for k in c) / 4)
    _assert_snake_order(centres, 6)

def test_neighbouring_sections_share_edges():
    s1, s2, s12 = _corners(1), _corners(2), _corners(12)
    # section 2 is west of section 1: its east edge is section 1's west edge
    for a, b in ((s2.se, s1.sw), (s2.ne, s1.nw)):
        assert (a.latitude, a.longitude) == pytest.approx((b.latitude, b.longitude), abs=1e-4)
    # section 12 is north of section 1: its south edge is section 1's north edge
    for a, b in ((s12.sw, s1.nw), (s12.se, s1.ne)):
        assert (a.latitude, a.longitude) == pytest.approx((b.latitude, b.longitude), abs=1e-4)
    assert s1.sw.longitude < s1.se.longitude and s1.sw.latitude < s1.nw.latitude  # corner order SE, SW, NW, NE
    assert "NW:" in str(s1)



@pytest.mark.parametrize("raw", ["04-11-082-04W6\n", "\t04-11-082-04W6\r\n", "04-11-082-04 W6M\t"])
def test_parse_ignores_tabs_and_newlines(raw):
    dls = DLSSystem()
    dls.parse(raw)
    assert (dls.legal_subdivision, dls.section, dls.township, dls.range_val, dls.meridian) == (4, 11, 82, 4, 6)
