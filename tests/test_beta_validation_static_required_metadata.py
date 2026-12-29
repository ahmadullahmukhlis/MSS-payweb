from pyweb.validation import Validator


def test_static_requirement_metadata_respects_conditional_missing():
    validator = Validator({
        "mode": "required|string",
        "name": "required|missing_if:mode,hidden",
        "note": "string",
        "secret": "missing_if:mode,hidden|string",
        "never": "missing",
    })
    assert validator.required_fields() == ("mode",)
    assert validator.optional_fields() == ("note",)
    assert validator.conditionally_missing_fields() == ("name", "secret")
    assert validator.prohibited_fields() == ("never",)
    assert validator.required_for({"mode": "hidden"}) == ("mode",)
    assert validator.required_for({"mode": "visible"}) == ("mode", "name")
