import pytest
from pyweb.validation_instant_window import InstantWindow

def window(**kwargs):
    return InstantWindow("2026-01-01T00:00:00Z", "2026-01-01T01:00:00Z", **kwargs)

def test_inclusive_start():
    assert window().contains('2026-01-01T00:00:00Z')

def test_exclusive_end():
    assert not window().contains('2026-01-01T01:00:00Z')

def test_inclusive_end():
    assert window(include_end=True).contains('2026-01-01T01:00:00Z')

def test_offset_equivalence():
    assert window().contains('2026-01-01T04:30:00+04:30')

def test_before_start():
    assert not window().contains('2025-12-31T23:59:59Z')

def test_naive_rejected():
    with pytest.raises(ValueError): window().contains('2026-01-01T00:00:00')

def test_reversed_window():
    with pytest.raises(ValueError): InstantWindow('2026-01-02T00:00:00Z', '2026-01-01T00:00:00Z')

def test_duration_budget():
    with pytest.raises(ValueError): window(max_seconds=3599)

def test_remaining_clamped():
    assert window().remaining('2026-01-02T00:00:00Z').total_seconds() == 0

def test_remaining_before_start():
    assert window().remaining('2025-12-31T00:00:00Z').total_seconds() == 3600
