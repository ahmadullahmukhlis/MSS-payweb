"""Validate latitude and longitude waypoint sequences with spherical distances. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from math import radians, sin, cos, asin, sqrt


def _parse(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 1000:
        return None
    for point in value:
        if type(point) is not list or len(point) != 2 or not all(type(v) in (int, float) for v in point):
            return None
        if not (-90 <= point[0] <= 90 and -180 <= point[1] <= 180):
            return None
    return value


def _km(a, b):
    lat, lon = map(radians, a)
    lat2, lon2 = map(radians, b)
    h = sin((lat2 - lat) / 2)**2 + cos(lat) * cos(lat2) * sin((lon2 - lon) / 2)**2
    return 12742 * asin(sqrt(min(1.0, h)))


def service_radius(center, km):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(_km(center, point) <= km for point in x)

    return Rule(check, "Invalid service radius.")


def leg_limit(km):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(_km(a, b) <= km for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid leg limit.")


def route_length(low, high):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return low <= sum(_km(a, b) for a, b in zip(x, x[1:])) <= high

    return Rule(check, "Invalid route length.")


def return_trip(tolerance):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len(x) >= 3 and _km(x[0], x[-1]) <= tolerance

    return Rule(check, "Invalid return trip.")


def minimum_separation(km):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(_km(a, b) >= km for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid minimum separation.")
