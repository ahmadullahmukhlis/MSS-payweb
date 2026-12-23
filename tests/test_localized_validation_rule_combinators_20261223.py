import pytest
from pyweb import localized_validation as v

def test_localized_rules():
    cases=[
        (v.nonblank(),"abc"," "),
        (v.finite_number(),3,float("nan")),
        (v.list_value(),[],{}),
        (v.object_value(),{},[]),
        (v.length_between(1,3),"ab","abcd"),
        (v.integer_between(1,3),2,True),
        (v.uuid_string(),"123e4567-e89b-12d3-a456-426614174000","bad"),
        (v.email_address(),"person@example.com","a..b@example.com"),
        (v.all_of(v.string(),v.nonblank()),"a"," "),
        (v.any_of(v.string(),v.integer()),1,False),
    ]
    for rule,good,bad in cases:
        assert v.validate({"x":good},{"x":[rule]})=={}
        assert v.validate({"x":bad},{"x":[rule]},{rule.name:"localized"})=={"x":["localized"]}
    for factory in (v.length_between,v.integer_between):
        with pytest.raises(ValueError):
            factory(3,1)
    with pytest.raises(ValueError):
        v.all_of()
    with pytest.raises(ValueError):
        v.any_of()
