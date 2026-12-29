from pyweb.validation import Validator


def test_sometimes_required_metadata_matches_absent_and_empty_fields():
    validator=Validator({"name":"sometimes|required|string","note":"present|nullable|string","kind":"required|string"})
    assert "name" in validator.optional_fields()
    assert validator.missing_required({"kind":"person","note":None})==()
    assert validator.missing_required({"kind":"person","note":None,"name":""})==("name",)
    assert not validator.passes({"kind":"person","note":None,"name":""})
    assert validator.missing_required({"kind":"person"})==("note",)
    assert validator.passes({"kind":"person","note":None})
