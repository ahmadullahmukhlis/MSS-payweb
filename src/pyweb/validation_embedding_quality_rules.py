"""Reject unusable dense embeddings before vector-store writes. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from math import isfinite, fsum
from .ai_vector_unit_normalization import vector_values


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 4096:
        return None
    try:
        data = vector_values(value, dimension=len(value))
        if all(isfinite(n) and abs(n) <= 1e100 for n in data):
            return data
    except (ValueError, OverflowError):
        pass
    return None


def unit_length(tolerance=1e-6):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return abs(fsum(n * n for n in x) - 1) <= tolerance

    return Rule(check, "Invalid unit length.")


def component_energy(fraction):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        peak = max(abs(n) for n in x)
        return peak > 0 and 1 <= fraction * fsum((n / peak) ** 2 for n in x)

    return Rule(check, "Invalid component energy.")


def active_dimensions(minimum, epsilon=0):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(abs(n) > epsilon for n in x) >= minimum

    return Rule(check, "Invalid active dimensions.")


def minimum_spread(delta):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return max(x) - min(x) >= delta

    return Rule(check, "Invalid minimum spread.")


def mean_bias(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return abs(fsum(x)) <= maximum * len(x)

    return Rule(check, "Invalid mean bias.")
