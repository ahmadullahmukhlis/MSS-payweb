from fractions import Fraction

import pytest

from pyweb.config_transfer_budget import (
    transfer_rate, transfer_capacity, transfer_duration, transfer_fits,
    transfer_shortfall, transfer_surplus, transfer_progress, transfer_remaining,
    transfer_eta, transfer_report,
)


def test_rate():
    assert transfer_rate("1KiB", "3s") == Fraction(1024, 3)
    with pytest.raises(ValueError):
        transfer_rate(1, 0)


def test_capacity():
    assert transfer_capacity("1KiB", "2m") == 122880
    with pytest.raises(ValueError):
        transfer_capacity(2**63 - 1, 2)


def test_duration():
    assert transfer_duration(1025, 1024) == 2
    with pytest.raises(ValueError):
        transfer_duration(1, 0)


def test_fits():
    assert transfer_fits(10, 5, 2)
    assert not transfer_fits(11, 5, 2)


def test_shortfall():
    assert transfer_shortfall(11, 5, 2) == 1
    assert transfer_shortfall(10, 5, 2) == 0


def test_surplus():
    assert transfer_surplus(9, 5, 2) == 1
    assert transfer_surplus(11, 5, 2) == 0


def test_progress():
    assert transfer_progress(10, 3) == Fraction(3, 10)
    assert transfer_progress(0, 0) == 1
    with pytest.raises(ValueError):
        transfer_progress(1, 2)


def test_remaining():
    assert transfer_remaining("1KiB", 24) == 1000
    with pytest.raises(ValueError):
        transfer_remaining(1, 2)


def test_eta():
    assert transfer_eta(11, 4, 3) == 3


def test_report():
    assert transfer_report(10, 4, 2, 2) == {
        "remaining": 6, "progress": Fraction(2, 5), "eta_seconds": 3,
        "fits": False, "shortfall": 2,
    }
