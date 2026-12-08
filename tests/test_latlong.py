import pytest
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate


@pytest.mark.parametrize("lat, lon, message", [
    (90.0001, 0, "Latitude"), (-90.0001, 0, "Latitude"),
    (0, 180.0001, "Longitude"), (0, -180.0001, "Longitude"),
])
def test_out_of_range_raises(lat, lon, message):
    with pytest.raises(ValueError, match=f"{message} .* out of range"):
        LatLongCoordinate(lat, lon)


def test_bounds_are_inclusive():
    assert LatLongCoordinate(90, 180).is_valid and LatLongCoordinate(-90, -180).is_valid


def test_str_and_repr():
    c = LatLongCoordinate(56.088921, -118.519384)
    assert str(c) == "56.08892, -118.51938"
    assert repr(c) == "<LatLongCoordinate: 56.088921, -118.519384>"
    assert str(LatLongCoordinate()) == "Invalid Coordinate"
    assert repr(LatLongCoordinate()) == "<LatLongCoordinate: Invalid>"


def test_equality():
    c = LatLongCoordinate(56.0, -118.0)
    assert c == LatLongCoordinate(56.0 + 5e-8, -118.0 - 5e-8)  # within 1e-7 degrees (~1 cm)
    assert c != LatLongCoordinate(56.0 + 1e-6, -118.0)
    assert c != LatLongCoordinate(56.0, -118.0 + 1e-6)
    assert LatLongCoordinate() != LatLongCoordinate()  # invalid never equals anything
    assert c != LatLongCoordinate(56.0)
    assert c != (56.0, -118.0)
