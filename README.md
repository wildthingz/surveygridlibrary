# Survey Grid Library

## Overview

Lack of free tools in Canada to work with the archaic DLS and NTS systems, led me to compile a semi-complete stand-alone library.

This library is meant to be used to convert DLS and NTS systems to human readable GPS coordinates.

This library is mostly based on Racine Ennis' [work](https://github.com/RaysceneNS/SurveyGridLibrary). For more details of please visit his [blog](https://racineennis.ca/2018/08/31/Nts-grid-coordinate-system.html)

Racine's DLS code covers all of Alberta Township System (ATS), but the database `coordinates.gz` is not extended to the DLS system used in eastern BC. I'm currently using an enhanced version of [this](https://github.com/Walker17/LegalAddressToLatLong) and [this](https://github.com/alephcom/dls/blob/master/generate/dls.cgi) code to approximate the coordinates for these regions.

## TODO

- Documentation
- Make better approximation
- Batch data conversion
- NTS conversion
- Unit Test

## Dependencies

- `zlib`
- `numpy`

## Other Resources Used

- https://gis.stackexchange.com/questions/182957/convert-plss-section-township-range-meridian-to-latitude-and-longitude-usin
- https://legallandconverter.com/
