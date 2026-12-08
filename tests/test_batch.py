import json
import subprocess
import sys

import pytest

from surveygrid import convert, convert_many, detect

DLS, NTS, UTM = "04-11-082-04W6", "C 26-F/93-K-11", "10U 5459000 499000"


@pytest.mark.parametrize("ref,system", [(DLS, "DLS"), ("NE-11-082-04 W6M", "DLS"), (NTS, "NTS"), (UTM, "UTM")])
def test_detect(ref, system):
    assert detect(ref) == system


@pytest.mark.parametrize("ref,candidates", [("garbage", "none"), ("A1-/W5", "DLS, NTS")])
def test_detect_unknown_or_ambiguous(ref, candidates):
    with pytest.raises(ValueError, match=candidates):
        detect(ref)


def test_convert_matches_forced_system():
    assert convert(f"  {UTM} ") == convert(UTM, system="utm")


def test_mixed_batch_bad_row_does_not_stop_it():
    refs = [UTM, "nope", f" {DLS} ", "", "04-40-082-04W6", NTS]
    results = list(convert_many(iter(refs)))
    assert [r.input for r in results] == [r.strip() for r in refs]
    assert [r.system for r in results] == ["UTM", None, "DLS", None, "DLS", "NTS"]
    assert [r.error is None for r in results] == [True, False, True, False, False, True]
    assert results[2].latitude == pytest.approx(56.0889, abs=1e-3)
    assert results[1].latitude is None and "candidates" in results[1].error
    assert results[3].error == "empty reference"


def test_forced_system_reports_parse_error():
    (r,) = convert_many([NTS], system="dls")
    assert r.system == "DLS" and r.error


def run_cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-m", "surveygrid", *args],
                          input=stdin, capture_output=True, text=True)


def test_cli_file_csv(tmp_path):
    path = tmp_path / "refs.txt"
    path.write_text(f"{DLS}\n\n{NTS}\n")
    p = run_cli("--file", str(path))
    assert p.returncode == 0, p.stderr
    lines = p.stdout.splitlines()
    assert lines[0] == "input,system,latitude,longitude,error"
    assert [l.split(",")[:2] for l in lines[1:]] == [[DLS, "DLS"], [NTS, "NTS"]]


def test_cli_stdin_json_lines_exit_1_on_bad_row():
    p = run_cli("--file", "-", "--json", stdin=f"{UTM}\nbad\n")
    assert p.returncode == 1
    rows = [json.loads(l) for l in p.stdout.splitlines()]
    assert [r["system"] for r in rows] == ["UTM", None]
    assert rows[1]["error"]


def test_cli_csv_column(tmp_path):
    path = tmp_path / "sheet.csv"
    path.write_text(f"id,ref\n1,{DLS}\n2,\"{UTM}\"\n")
    p = run_cli("--file", str(path), "--column", "ref", "--system", "dls")
    assert p.returncode == 1  # UTM forced as DLS fails
    assert p.stdout.splitlines()[1].startswith(f"{DLS},DLS,56.")
    assert run_cli("--file", str(path), "--column", "missing").returncode == 2
