from datetime import timedelta
from pyweb.validation_instant_window import InstantWindow

def test_duration():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.duration()==timedelta(seconds=10)

def test_elapsed():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.elapsed('2026-01-01T00:00:05+00:00')==timedelta(seconds=5)

def test_is_before():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.is_before('2025-12-31T23:59:59+00:00')

def test_is_after():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.is_after('2026-01-01T00:00:10+00:00')

def test_overlaps():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.overlaps(w)

def test_intersection():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.intersection(w).duration()==w.duration()

def test_shift():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.shift(timedelta(seconds=5)).start.second==5

def test_clamp():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.clamp('2026-01-01T00:00:20+00:00')==w.end

def test_as_dict():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert w.as_dict()['include_end'] is False

def test_from_dict():
    w=InstantWindow('2026-01-01T00:00:00+00:00','2026-01-01T00:00:10+00:00')
    assert InstantWindow.from_dict(w.as_dict()).as_dict()==w.as_dict()
