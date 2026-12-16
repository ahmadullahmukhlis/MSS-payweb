from pyweb.validation import Validator

def test_validator_field_catalog():
    validator=Validator({"id":"required|integer","name":"string","extra":"sometimes|required","email":"required_if:name,A|email"})
    assert validator.field_names()==("id","name","extra","email")
    assert validator.required_fields()==("id",)
