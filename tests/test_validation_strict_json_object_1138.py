from pyweb.validation import Validator
def test_json_object_rejects_ambiguous_values():
    v=Validator({"payload":"required|json_object"})
    assert v.passes({"payload":'{"a":{"b":1}}'})
    for value in ('[]','{"a":1,"a":2}','{"a":{"b":1,"b":2}}','{"a":NaN}'):
        assert v.fails({"payload":value})
