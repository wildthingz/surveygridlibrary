from typing import Optional, Iterator
from surveygrid.latlong.latlong_coordinate import LatLongCoordinate

class LatLongCorners:
    """
    Represents a rectangular bounding box defined by 4 geodetic corners.
    """
    def __init__(self, se: LatLongCoordinate, sw: LatLongCoordinate,
                 nw: LatLongCoordinate, ne: LatLongCoordinate) -> None:
        self.se = se
        self.sw = sw
        self.nw = nw
        self.ne = ne

    @property
    def valid_corners_count(self) -> int:
        return sum(1 for c in self.corners if c.is_valid)

    @property
    def corners(self) -> Iterator[LatLongCoordinate]:
        yield self.se
        yield self.sw
        yield self.nw
        yield self.ne

    def __str__(self) -> str:
        return (
            f"NW: {self.nw} | NE: {self.ne}\n"
            f"SW: {self.sw} | SE: {self.se}"
        )