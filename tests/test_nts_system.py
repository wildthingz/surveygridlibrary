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

def test_str_round_trips():
    nts = NTSSystem()
    nts.parse("C 26-F/93-K-11")
    assert str(nts) == "C 026-F/093-K-11"
    assert repr(nts) == "<NTSSystem: C 026-F/093-K-11>"
    again = NTSSystem()
    again.parse(str(nts))
    assert str(again) == str(nts)

# --- Geometry checks ---
# Every NTS level is a grid numbered from the SE corner, snaking westwards then back east.

def _snake(i, width):
    """(row from south, column from east) of the i-th cell (0-based)."""
    row, col = divmod(i, width)
    return row, (col if row % 2 == 0 else width - 1 - col)

BASE = {"quarter": "A", "unit": 1, "block": "A", "series": 93, "area": "A", "sheet": 1}

def _point(**kw):
    f = {**BASE, **kw}
    nts = NTSSystem()
    nts.parse(f"{f['quarter']} {f['unit']}-{f['block']}/{f['series']}-{f['area']}-{f['sheet']}")
    return nts.to_latlong()

# (field, values in numbering order, grid width, cell height deg, cell width deg)
LEVELS = [
    ("area", "ABCDEFGHIJKLMNOP", 4, 1, 2),
    ("sheet", range(1, 17), 4, 1 / 4, 1 / 2),        # 15' x 30'
    ("block", "ABCDEFGHIJKL", 4, 1 / 12, 1 / 8),     # 5' x 7.5'
    ("unit", range(1, 101), 10, 1 / 120, 1 / 80),    # 30" x 45"
    ("quarter", "ABCD", 2, 1 / 240, 1 / 160),
]

@pytest.mark.parametrize("field, value, row, col, dlat, dlon", [
    (field, v, *_snake(i, width), dlat, dlon)
    for field, values, width, dlat, dlon in LEVELS
    for i, v in enumerate(values)
])
def test_each_level_steps_by_its_cell_size(field, value, row, col, dlat, dlon):
    base, p = _point(), _point(**{field: value})
    assert p.latitude - base.latitude == pytest.approx(row * dlat, abs=1e-9)
    assert p.longitude - base.longitude == pytest.approx(-col * dlon, abs=1e-9)  # west is negative

# SE corner (lat N, lon W) of each series, from the NTS index.
SERIES_SE = {82: (48, 112), 83: (52, 112), 92: (48, 120), 93: (52, 120), 94: (56, 120),
             102: (48, 128), 103: (52, 128), 104: (56, 128), 114: (56, 136)}

@pytest.mark.parametrize("series, se", SERIES_SE.items())
def test_point_is_centre_of_quarter_unit(series, se):
    p = _point(series=series)
    assert p.latitude == pytest.approx(se[0] + 1 / 480, abs=1e-9)
    assert p.longitude == pytest.approx(-(se[1] + 1 / 320), abs=1e-9)

def test_every_series_in_table_is_tested():
    from surveygrid.nts.nts_system_converter import NTSSystemConverter
    assert set(NTSSystemConverter.LAT_SERIES) == set(SERIES_SE)

@pytest.mark.parametrize("series, area, sw_lat, sw_lon", [
    (92, "G", 49, -124),   # 92G Vancouver: 49-50N, 122-124W
    (93, "K", 54, -126),   # 93K Fort Fraser: 54-55N, 124-126W
    (82, "J", 50, -116),   # 82J Kananaskis Lakes: 50-51N, 114-116W
])
def test_known_map_areas(series, area, sw_lat, sw_lon):
    # The SE-most and NW-most points of a map area stay inside its 1 x 2 degree box.
    se_most = _point(series=series, area=area)
    nw_most = _point(series=series, area=area, sheet=13, block="L", unit=91, quarter="C")
    for p in (se_most, nw_most):
        assert sw_lat < p.latitude < sw_lat + 1
        assert sw_lon < p.longitude < sw_lon + 2
