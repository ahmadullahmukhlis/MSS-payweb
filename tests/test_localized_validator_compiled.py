import pytest
from pyweb.localized_validation import LocalizedValidator,Rule,required,string,integer
from pyweb.validation import ValidationError

def validator(**options):
    return LocalizedValidator({"name":[required(),string()]},
        {"en":{"required":"Required","string":"Text only","unknown":"Unknown field"},
         "fa":{"required":"ضروری"},"fa-AF":{"name.required":"نام ضروری است"}},**options)

def test_region_field_message():
    assert validator(bail=True).errors({},locale="fa-AF")=={"name":["نام ضروری است"]}

def test_language_fallback():
    assert validator(bail=True).errors({},locale="fa-IR")=={"name":["ضروری"]}

def test_default_fallback():
    assert validator().errors({"name":1},locale="ps")=={"name":["Text only"]}

def test_unknown_keys_private():
    assert validator(reject_unknown=True).errors({"name":"a","password":"secret"})=={"_payload":["Unknown field"]}

def test_validated_projection():
    assert validator().validate({"name":"a","other":2})=={"name":"a"}

def test_validation_error():
    with pytest.raises(ValidationError):validator().validate({})

def test_snapshot_configuration():
    rules=[required()];catalog={"required":"Required"}
    v=LocalizedValidator({"name":rules},{"en":catalog})
    rules.clear();catalog["required"]="changed"
    assert v.errors({})=={"name":["Required"]}

def test_non_boolean_rule():
    v=LocalizedValidator({"x":[Rule("bad",lambda v:1)]},{"en":{}})
    with pytest.raises(TypeError):v.errors({"x":1})

def test_awaitable_rule():
    async def check(v):return True
    v=LocalizedValidator({"x":[Rule("bad",check)]},{"en":{}})
    with pytest.raises(TypeError):v.errors({"x":1})

def test_batch_and_missing_messages():
    v=LocalizedValidator({"x":[integer()]},{"en":{}})
    assert v.missing_messages()==(("x","integer"),)
    assert v.batch_results([{"x":1},{"x":True}])==({},{"x":["integer"]})
    with pytest.raises(ValueError):v.batch_results([{},{}],maximum=1)
