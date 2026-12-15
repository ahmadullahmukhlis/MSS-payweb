from pyweb.validation_catalog import RULES,compile_extra
def test_strict_boolean_rule():
    check=RULES["boolean_strict"][1]
    for value in (True,False):assert check(value,{},None)
    for value in (0,1,"true","false",None):assert not check(value,{},None)
    assert compile_extra("boolean_strict") is not None
