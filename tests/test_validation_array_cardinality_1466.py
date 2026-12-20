from pyweb.validation_array_cardinality import array_cardinality
def test_array():
    assert array_cardinality([])
    assert not array_cardinality([],minimum=1)
    assert not array_cardinality([1,2],maximum=1)
    assert not array_cardinality("ab")
    assert array_cardinality([1,2],item_rule=lambda v:type(v) is int)
    assert not array_cardinality([1,"a"],item_rule=lambda v:type(v) is int)
