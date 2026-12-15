from pyweb.validation import Validator

def test_ascii_rules():
    alpha=Validator({"value":"required|alpha_ascii"})
    alnum=Validator({"value":"required|alpha_num_ascii"})
    assert alpha.passes({"value":"Abc"})
    assert alpha.fails({"value":"Abc1"})
    assert alnum.passes({"value":"Abc1"})
    for value in ("é","سلام","١","a-b",""):
        assert alnum.fails({"value":value})
