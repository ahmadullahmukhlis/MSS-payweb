import pytest
from pyweb.http_entity_tag_contract import etag_list,etag_parse,etag_format

def test_valid_tags():
    assert etag_list(' "a,b",\tW/"x" ')==['"a,b"','W/"x"']
    assert etag_list("\t* ")==["*"]
    assert len(etag_list(",".join(['"a"']*128)))==128

@pytest.mark.parametrize("value",[None,'\n*','\u00a0*',','.join(['"a"']*129),'"'+'a'*8192+'"'])
def test_invalid_list(value):
    with pytest.raises(ValueError):etag_list(value)

def test_invalid_format():
    with pytest.raises(ValueError):etag_parse(None)
    with pytest.raises(ValueError):etag_format("a",weak=1)
