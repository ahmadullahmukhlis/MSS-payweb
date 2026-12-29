from pyweb.validation import Validator


def test_missing_required_reports_present_only_fields_without_rejecting_null():
    validator = Validator({
        "mode": "required|string",
        "name": "required|string",
        "note": "present|nullable|string",
        "detail": "present|missing_if:mode,hidden|nullable|string",
    })
    assert validator.missing_required({"mode": "visible"}) == ("name", "note", "detail")
    assert validator.missing_required({"mode": "hidden", "name": "Ada", "note": None}) == ()
    assert validator.missing_required({"mode": "visible", "name": "Ada", "note": None, "detail": None}) == ()
    assert validator.validate({"mode": "hidden", "name": "Ada", "note": None})["note"] is None
