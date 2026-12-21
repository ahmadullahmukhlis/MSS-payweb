from pyweb.validation_mutually_exclusive_fields import field_group, populated_fields, missing_group_fields, field_group_cardinality, all_or_none_fields, exactly_one_field, select_exclusive_field, field_group_errors, required_group_selection, exclusive_group_rule

def test_field_group():
    assert field_group(['a','b'])==('a','b')


def test_populated_fields():
    assert populated_fields({'a':False},['a','b'])==('a',)


def test_missing_group_fields():
    assert missing_group_fields({'a':1},['a','b'])==('b',)


def test_field_group_cardinality():
    assert field_group_cardinality({'a':1},['a','b'],minimum=1,maximum=1)


def test_all_or_none_fields():
    assert not all_or_none_fields({'a':1},['a','b'])


def test_exactly_one_field():
    assert exactly_one_field({'a':1},['a','b'])


def test_select_exclusive_field():
    assert select_exclusive_field({'a':1},['a','b'])==('a',1)


def test_field_group_errors():
    assert field_group_errors({}, {'payment':['card','cash']})=={'payment':'exclusive'}


def test_required_group_selection():
    assert required_group_selection({'kind':'x','a':1},'kind',{'x':['a','b']})==('a',1)


def test_exclusive_group_rule():
    assert exclusive_group_rule(['a','b'],required=True)({'b':0})
