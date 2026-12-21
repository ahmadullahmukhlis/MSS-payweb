from pyweb.validation_dependent_fields import conditions_match, require_if_conditions, prohibit_if_conditions, required_by_value, exclude_when, dependent_field_errors, conditional_rule, field_relation, dependent_fields_report, validate_dependent_fields

def test_conditions_match():
    assert conditions_match({'a':1},{'a':1})


def test_require_if_conditions():
    assert not require_if_conditions({'a':1},'b',{'a':1})


def test_prohibit_if_conditions():
    assert prohibit_if_conditions({'a':1},'b',{'a':1})


def test_required_by_value():
    assert required_by_value({'type':'a'},'type',{'a':['name']})==('name',)


def test_exclude_when():
    assert exclude_when({'a':1,'b':2},['b'],{'a':1})=={'a':1}


def test_dependent_field_errors():
    assert dependent_field_errors({'a':1},{'b':{'a':1}})=={'b':'required'}


def test_conditional_rule():
    assert conditional_rule({'a':1},lambda d:False)({'a':2})


def test_field_relation():
    assert field_relation({'a':1,'b':2},'a','b',lambda a,b:a<b)


def test_dependent_fields_report():
    assert dependent_fields_report({'a':1},required={'b':{'a':1}},prohibited={})['missing']=={'b':'required'}


def test_validate_dependent_fields():
    assert validate_dependent_fields({'a':1},required={},prohibited={})=={'a':1}
