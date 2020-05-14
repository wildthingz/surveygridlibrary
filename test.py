#!/usr/bin/env python

from surveygrid.dls.dls_system import dls_system



testcase = '1-1-1-1W9'
dls_test = dls_system()

dls_test.parse(testcase)
print(dls_test)
coordinates = dls_test.to_latlong()
print(coordinates)
