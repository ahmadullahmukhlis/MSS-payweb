"""Exact transfer budget calculations for configured byte and time limits."""
from fractions import Fraction
from .config_byte_quantities import byte_quantity
from .config_duration_values import parse_duration


def transfer_rate(bytes_count, duration):
    seconds = parse_duration(duration)
    if not seconds:
        raise ValueError("Duration must be positive")
    return Fraction(byte_quantity(bytes_count), seconds)


def transfer_capacity(rate, duration):
    return byte_quantity(byte_quantity(rate) * parse_duration(duration))


def transfer_duration(bytes_count, rate):
    n, speed = byte_quantity(bytes_count), byte_quantity(rate)
    if not speed:
        raise ValueError("Rate must be positive")
    return -(-n // speed)


def transfer_fits(bytes_count, rate, duration):
    return transfer_duration(bytes_count, rate) <= parse_duration(duration)


def transfer_shortfall(bytes_count, rate, duration):
    return max(0, byte_quantity(bytes_count) - byte_quantity(rate) * parse_duration(duration))


def transfer_surplus(bytes_count, rate, duration):
    return max(0, byte_quantity(rate) * parse_duration(duration) - byte_quantity(bytes_count))


def transfer_progress(total, completed):
    total, completed = byte_quantity(total), byte_quantity(completed)
    if completed > total:
        raise ValueError("Completed bytes exceed total")
    return Fraction(completed, total) if total else Fraction(1)


def transfer_remaining(total, completed):
    transfer_progress(total, completed)
    return byte_quantity(total) - byte_quantity(completed)


def transfer_eta(total, completed, rate):
    return transfer_duration(transfer_remaining(total, completed), rate)


def transfer_report(total, completed, rate, deadline):
    remaining = transfer_remaining(total, completed)
    eta = transfer_duration(remaining, rate)
    return {
        "remaining": remaining,
        "progress": transfer_progress(total, completed),
        "eta_seconds": eta,
        "fits": eta <= parse_duration(deadline),
        "shortfall": transfer_shortfall(remaining, rate, deadline),
    }
