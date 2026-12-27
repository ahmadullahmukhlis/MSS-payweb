from pyweb.validation import cross_field_equal,cross_field_errors

def test_equal():
    rules={"match":cross_field_equal(["a","b"])}
    assert cross_field_errors({"a":{"n":1},"b":{"n":1}},rules)=={}
    assert cross_field_errors({"a":1,"b":True},rules)=={"a":["Values must match"]}
    assert cross_field_errors({"a":1},rules)=={}
