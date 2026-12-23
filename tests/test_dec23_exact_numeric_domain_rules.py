import pytest
from pyweb import validation_numeric as n

def test_exact_domain_rules():
    assert n.decimal_digit_count("12.30")==4
    assert n.whole_digit_count("0.12")==1
    assert n.whole_digit_count("123.45")==3
    assert n.integer_multiple_between("6",2,0,10)
    assert not n.integer_multiple_between("6.5",2,0,10)
    assert n.decimal_grid_contains("0.3","0.1","0.1",0,1)
    assert not n.decimal_grid_contains("0.35","0.1","0.1",0,1)
    assert n.ratio_between(1,3,"0.3","0.34")
    assert n.exact_sum_between(["0.1","0.2"],"0.3","0.3")
    assert n.exact_difference_between("0.3","0.1","0.2","0.2")
    assert n.exact_product_between("0.1","0.3","0.03","0.03")
    assert n.relative_error_within("101",100,"0.01")
    assert not n.relative_error_within("102",100,"0.01")
    assert n.monotonic_numbers(["3","2","2"],descending=True)
    assert not n.monotonic_numbers(["3","2","2"],descending=True,strict=True)
    with pytest.raises(ValueError): n.exact_sum_between([1,2],0,3,maximum=1)
    with pytest.raises(ValueError): n.ratio_between(1,0,0,1)
