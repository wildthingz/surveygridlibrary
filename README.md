# Survey Grid Library

`surveygrid` converts Canadian survey references to latitude/longitude: DLS (Dominion Land Survey, e.g. `04-11-082-04W6`), BC-style NTS (National Topographic System, e.g. `C 26-F/93-K-11`) and UTM (e.g. `10U 5459000 499000`). It works on one reference or a whole file, from Python or the command line, and has no runtime dependencies.

## Changes in this version (2.0.0)

If you used 1.x, expect different numbers:

- **DLS results moved.** 1.x silently fell back to a township approximation that could be hundreds of metres to kilometres off. 2.0 always uses the bundled section-corner data. `04-11-082-04W6` was `56.0899, -118.5295` and is now `56.0889, -118.5194`.
- **DLS quarters** (`NE-11-082-04W6`) return the quarter centre. LSDs return the LSD centre.
- **DLS raises** `ValueError` when a section is not in the survey data, where 1.x approximated it.
- **UTM band letters are latitude bands.** `10S` means band S (32-40°N, California), not the southern hemisphere. Southern bands are C-M. Canadian bands like `10U` and `9V` now parse. Northern `N` inputs from 1.x (`10N 6280800 571842`) still give the same answer, because band N is northern too. Southern `S` inputs must now use their real band, e.g. `56H` for Sydney.
- **UTM wraps across the antimeridian** instead of clamping to ±180°. Out-of-range results raise `ValueError` instead of being clamped to the poles.
- **NTS rejects** trailing junk (`C 26-F/93-K-111`) and unsupported series.
- **New:** batch conversion (`convert`, `convert_many`, `detect`, CLI `--file`).
- **numpy is no longer a dependency.**

## Install

Python 3.9+.

```bash
pip install git+https://github.com/wildthingz/surveygridlibrary
```

From a clone:

```bash
git clone https://github.com/wildthingz/surveygridlibrary
cd surveygridlibrary
pip install .
```

## Quick start

### Python

```python
from surveygrid import DLSSystem, NTSSystem, UTMSystem

dls = DLSSystem()
dls.parse("04-11-082-04W6")
print(dls.to_latlong())

nts = NTSSystem()
nts.parse("C 26-F/93-K-11")
print(nts.to_latlong())

utm = UTMSystem()
utm.parse("10U 5459000N 499000E")
print(utm.to_latlong())
```

```
56.08892, -118.51938
54.60625, -125.32187
49.28375, -123.01375
```

`to_latlong()` returns a `LatLongCoordinate`. Its `.latitude` and `.longitude` are full-precision floats. `str()` rounds to 5 decimals.

### CLI

```console
$ surveygrid --dls "04-11-082-04W6"
DLS: 04-11-082-04W6
Coordinates: 56.08891558647156, -118.51938056945801

$ surveygrid --nts "C 26-F/93-K-11"
NTS: C 26-F/93-K-11
Coordinates: 54.60625, -125.32187499999999

$ surveygrid --utm "10U 5459000 499000"
UTM: 10U 5459000 499000
Coordinates: 49.28375186921829, -123.01375021655763

$ surveygrid --dls "NE-11-082-04W6" --json
{
  "type": "DLS",
  "input": "NE-11-082-04W6",
  "latitude": 56.09794330596924,
  "longitude": -118.5030632019043,
  "valid": true
}
```

`python -m surveygrid` works the same as `surveygrid`. On bad input it prints `Error: ...` to stderr (or `{"error": ...}` with `--json`) and exits 1.

## Batch conversion

### Python

`convert` handles one reference and `convert_many` handles many. Both detect the system per reference unless you pass `system="dls"|"nts"|"utm"`. `convert_many` yields one `Result(input, system, latitude, longitude, error)` per input, in order. A bad row sets `error` and does not stop the batch.

```python
from surveygrid import convert, convert_many, detect

print(convert("04-11-082-04W6"))
print(detect("10U 5459000 499000"))
for r in convert_many(["NE-11-082-04W6", "10U 5459000 499000", "nonsense"]):
    print(r)
```

```
56.08892, -118.51938
UTM
Result(input='NE-11-082-04W6', system='DLS', latitude=56.09794330596924, longitude=-118.5030632019043, error=None)
Result(input='10U 5459000 499000', system='UTM', latitude=49.28375186921829, longitude=-123.01375021655763, error=None)
Result(input='nonsense', system=None, latitude=None, longitude=None, error="Cannot tell the system of 'nonsense' (candidates: none)")
```

### CLI

`--file PATH` reads one reference per line (`-` for stdin). Add `--column NAME` to read that column of a CSV instead. `--system dls|nts|utm` skips detection. Output is CSV, or JSON lines with `--json`.

```console
$ cat wells.csv
well,location
A,04-11-082-04W6
B,C 26-F/93-K-11
C,10U 5459000 499000
D,04-11-082-04E6

$ surveygrid --file wells.csv --column location
input,system,latitude,longitude,error
04-11-082-04W6,DLS,56.08891558647156,-118.51938056945801,
C 26-F/93-K-11,NTS,54.60625,-125.32187499999999,
10U 5459000 499000,UTM,49.28375186921829,-123.01375021655763,
04-11-082-04E6,DLS,,,East Meridian is not supported.
$ echo $?
1

$ surveygrid --file wells.csv --column location --json
{"input": "04-11-082-04W6", "system": "DLS", "latitude": 56.08891558647156, "longitude": -118.51938056945801, "error": null}
{"input": "C 26-F/93-K-11", "system": "NTS", "latitude": 54.60625, "longitude": -125.32187499999999, "error": null}
{"input": "10U 5459000 499000", "system": "UTM", "latitude": 49.28375186921829, "longitude": -123.01375021655763, "error": null}
{"input": "04-11-082-04E6", "system": "DLS", "latitude": null, "longitude": null, "error": "East Meridian is not supported."}
```

Each data row gives one output row, so the output lines up with the spreadsheet. A blank cell comes out as an `empty reference` error. The exit code is **0** if every row converted and **1** if any row failed. Failed rows are still written. Bad arguments (missing file, unknown column) exit 2.

## Supported formats and accuracy

### DLS

| | |
|---|---|
| Input | `LSD-SEC-TWP-RGE-W M`, e.g. `04-11-082-04W6`, `4-11-82-4 W6M`, `NE-11-082-04W6` (quarters NE/NW/SE/SW). Case and whitespace are ignored. |
| Returns | Centre of the LSD, or centre of the quarter. Interpolated between the section's four surveyed corners in the bundled data (`surveygrid/dls/coordinates.gz`). |
| Coverage | West meridians W1-W6 only. Sections must be in the bundled data. East meridians, and sections missing from the data, raise `ValueError`. |
| Accuracy | Limited by the section-corner data and straight-line interpolation inside the section. An LSD is about 400 m square. |

### NTS (BC style)

| | |
|---|---|
| Input | `Q UNIT-BLOCK/SERIES-AREA-SHEET`, e.g. `C 26-F/93-K-11`. Q is A-D, unit 1-100, block A-L, area A-P, sheet 1-16. Spaces are optional. |
| Returns | Centre of the quarter-unit. |
| Coverage | Series 82, 83, 92, 93, 94, 102, 103, 104, 114 (`NTSSystemConverter.LAT_SERIES`). |
| Accuracy | Exact grid arithmetic. The point is the centre of a cell 1/240° high by 1/160° wide (about 460 m x 400 m at 55°N). |

### UTM

| | |
|---|---|
| Input | `ZONE+BAND NORTHING EASTING`, e.g. `10U 5459000 499000`. Zone 1-60 and band C-X (no I/O). An explicit `N`/`E` suffix sets the order: `10U 499000E 5459000N`. Commas, semicolons and `10 U` are accepted. |
| Returns | The point itself. |
| Coverage | Global. The band is a **latitude band**: C-M are south, N-X are north, so `10S` is northern California. Longitude wraps across the antimeridian. |
| Accuracy | Within 0.25 m of pyproj inside a zone (tested at latitudes 45°S-83.9°N, out to the zone edge) and within 0.5 m past the antimeridian. |

## Errors

Every bad input raises `ValueError` with a message saying what is wrong:

- Malformed strings: `Invalid DLS format: ...`, `Invalid NTS format: ...`, `Invalid UTM format. Expected: Zone+Band(C-X) Northing Easting`.
- Out-of-range parts: `Legal sub division must be in the range 1-16`, `Township must be 1-127`, `Zone must be 1-60`, `Sheet must be 1-16`, and so on.
- Unsupported input: `East Meridian is not supported.` or `Series must be one of [82, 83, ...]`.
- DLS sections missing from the data: `1-1-1-1-W6 is not in the survey data`.
- UTM values that land off the globe: `Latitude 900.18... out of range`.
- `convert`/`detect` when the system can't be told: `Cannot tell the system of 'nonsense' (candidates: none)`. An unknown `system=` gives `Unknown system 'foo': use dls, nts or utm`.

`convert_many` and the CLI `--file` mode catch these errors per row (see above).

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[test]"   # pytest, pyproj
pytest
```

The pyproj cross-checks are skipped if pyproj isn't installed. CI runs on Python 3.9-3.13 (`.github/workflows/test.yml`).

## Attribution

- Based on Racine Ennis' [work](https://github.com/RaysceneNS/SurveyGridLibrary) and [blog](https://racineennis.ca/2018/08/31/Nts-grid-coordinate-system.html).
- Eastern BC DLS support inspired by [alephcom](https://github.com/alephcom/dls/blob/master/generate/dls.cgi).
- UTM conversion logic adapted from Sami Salkosuo's [blog](https://www.ibm.com/developerworks/java/library/j-coordconvert/index.html#download) and [Wikipedia](https://en.wikipedia.org/wiki/Meridian_arc#Series_in_terms_of_the_parametric_latitude).
- Other references: [GIS StackExchange](https://gis.stackexchange.com/questions/182957/convert-plss-section-township-range-meridian-to-latitude-and-longitude-usin) and [legallandconverter.com](https://legallandconverter.com/).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
