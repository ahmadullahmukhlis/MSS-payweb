from pyweb.validation import Validator


def test_required_inspection_respects_prohibited_field_precedence():
    validator = Validator({"mode": "required|string", "name": "required|missing_if:mode,hidden"})
    assert validator.validate({"mode": "hidden"}) == {"mode": "hidden"}
    assert validator.required_for({"mode": "hidden"}) == ("mode",)
    assert validator.missing_required({"mode": "hidden"}) == ()
    assert validator.missing_required({"mode": "visible"}) == ("name",)
    assert validator.validate({"mode": "visible", "name": "Ada"}) == {"mode": "visible", "name": "Ada"}
