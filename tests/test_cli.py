import json
import sys
import pytest
from surveygrid.__main__ import main


def _run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["surveygrid", *args])
    main()


@pytest.mark.parametrize("flag, value, lat, lon", [
    ("--dls", "04-11-082-04W6", 56.08892, -118.51938),
    ("--nts", "C 26-F/93-K-11", 54.60625, -125.321875),  # worked by hand from the NTS steps
    ("--utm", "10U 5459000 499000", 49.283752, -123.013750),  # pyproj
])
def test_text_and_json_output(monkeypatch, capsys, flag, value, lat, lon):
    _run(monkeypatch, flag, value)
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"{flag[2:].upper()}: {value}"
    got_lat, got_lon = map(float, out[1].removeprefix("Coordinates: ").split(", "))
    assert (got_lat, got_lon) == pytest.approx((lat, lon), abs=1e-5)

    _run(monkeypatch, flag, value, "--json")
    data = json.loads(capsys.readouterr().out)
    assert data == {"type": flag[2:].upper(), "input": value, "latitude": got_lat,
                    "longitude": got_lon, "valid": True}


@pytest.mark.parametrize("json_flag", [False, True])
def test_error_exits_1(monkeypatch, capsys, json_flag):
    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--dls", "garbage", *(["--json"] if json_flag else []))
    assert exc.value.code == 1
    out, err = capsys.readouterr()
    if json_flag:
        assert json.loads(out) == {"error": "Invalid DLS format: garbage"}
    else:
        assert err == "Error: Invalid DLS format: garbage\n"
