"""Filter geographic coordinates by validity, antimeridian boxes, latitude bands, wrapped meridians and hemisphere. Operations return a new scoped Query and never execute it."""

from sqlalchemy import and_, or_, func
from .orm_tools import column

def _valid(a, b):
    return and_(a.between(-90, 90), b.between(-180, 180))



def invalid(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(or_(a.is_(None), b.is_(None), ~a.between(-90, 90), ~b.between(-180, 180)))


def bounding_box(query, left, right, south, west, north, east):
    a, b = column(query.model, left), column(query.model, right)
    if not -90 <= south <= north <= 90 or not -180 <= west <= 180 or not -180 <= east <= 180:
        raise ValueError("Invalid bounds")
    longitude = b.between(west, east) if west <= east else or_(b >= west, b <= east)
    return query.filter(a.between(south, north), b.between(-180, 180), longitude)


def latitude_band(query, left, right, center, radius):
    a, b = column(query.model, left), column(query.model, right)
    if not -90 <= center <= 90 or radius < 0:
        raise ValueError("Invalid latitude band")
    return query.filter(_valid(a, b), func.abs(a - center) <= radius)


def near_meridian(query, left, right, longitude, tolerance):
    a, b = column(query.model, left), column(query.model, right)
    if not -180 <= longitude <= 180 or not 0 <= tolerance <= 180:
        raise ValueError("Invalid meridian")
    delta = func.abs(b - longitude)
    return query.filter(_valid(a, b), or_(delta <= tolerance, delta >= 360 - tolerance))


def quadrant(query, left, right, north, east):
    a, b = column(query.model, left), column(query.model, right)
    if type(north) is not bool or type(east) is not bool:
        raise ValueError("Expected hemisphere flags")
    return query.filter(_valid(a, b), a >= 0 if north else a < 0, b >= 0 if east else b < 0)
