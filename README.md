# Survey Grid Library

## Overview

Lack of free tools in Canada to work with the archaic DLS (Dominion Land Survey) and NTS (National Topographic System) systems led to the creation of this library. It serves as a semi-complete stand-alone tool for converting these grid references into human-readable GPS coordinates.

This library also supports converting UTM (Universal Transverse Mercator) to GPS coordinates.

### Attribution

- Based on Racine Ennis' [work](https://github.com/RaysceneNS/SurveyGridLibrary) and [blog](https://racineennis.ca/2018/08/31/Nts-grid-coordinate-system.html).
- Eastern BC DLS support inspired by [alephcom](https://github.com/alephcom/dls/blob/master/generate/dls.cgi).
- UTM conversion logic adapted from Sami Salkosuo's [blog](https://www.ibm.com/developerworks/java/library/j-coordconvert/index.html#download) and [Wikipedia](https://en.wikipedia.org/wiki/Meridian_arc#Series_in_terms_of_the_parametric_latitude).

## Install

after cloning the repository:

```bash
git clone [https://gitlab.com/hateaf/surveygridlibrary.git](https://gitlab.com/hateaf/surveygridlibrary.git)
cd surveygridlibrary
pip install .

```

## Usage


### Python API

#### DLS (Dominion Land Survey)

```python
from surveygrid import DLSSystem

dls = DLSSystem()
dls.parse("04-11-082-04W6")
coord = dls.to_latlong()
print(coord)  # 56.089..., -118.529...
```

#### NTS (National Topographic System)

```python
from surveygrid import NTSSystem

nts = NTSSystem()
nts.parse("C 26-F/93-K-11")
print(nts.to_latlong())
```

#### UTM (Universal Transverse Mercator)

```python
from surveygrid import UTMSystem

utm = UTMSystem()
utm.parse("10N 6280800 571842")
print(utm.to_latlong())
```

### CLI

You can use the `surveygrid` command directly from your terminal after installation.

#### Basic Usage

```bash
# Convert DLS
surveygrid --dls "04-11-082-04W6"

# Convert NTS
surveygrid --nts "C 26-F/93-K-11"

# Convert UTM
surveygrid --utm "10N 6280800 571842"
```

#### JSON Output

Useful for piping into other tools (like `jq`).

```bash
surveygrid --dls "04-11-082-04W6" --json
```

Output:

```json
{
  "type": "DLS",
  "input": "04-11-082-04W6",
  "latitude": 56.0899,
  "longitude": -118.5295,
  "valid": true
}
```


## Dependencies

- `numpy`

## Other Resources Used

- https://gis.stackexchange.com/questions/182957/convert-plss-section-township-range-meridian-to-latitude-and-longitude-usin
- https://legallandconverter.com/

## TODO

- [ ] Documentation improvements
- [ ] Batch data conversion API enhancement
- [ ] Increased Unit Test coverage
