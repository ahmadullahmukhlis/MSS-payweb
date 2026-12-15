from pyweb.validation import Validator

def test_datetime_tz_requires_explicit_valid_offset():
    v=Validator({"stamp":"required|datetime_tz"})
    for stamp in ("2026-12-15T12:00:00Z","2026-12-15T12:00:00.123+04:30"):
        assert v.passes({"stamp":stamp})
    for stamp in ("2026-12-15T12:00:00","2026-02-30T12:00:00Z","2026-12-15T12:00:00+04:99","2026-12-15","2026-12-15T25:00:00Z"):
        assert v.fails({"stamp":stamp})
