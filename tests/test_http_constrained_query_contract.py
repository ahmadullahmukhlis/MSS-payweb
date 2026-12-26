import pytest
from pyweb.http_query_pair_contract import query_constrained

FIELDS = {"page":"integer","tags":"list","active":"boolean","q":"text"}
RULES = {"page":{"minimum":1,"maximum":50},"tags":{"max_length":2,"choices":["a","b"]},"q":{"min_length":2}}

def test_defaults_and_constraints():
    assert query_constrained("tags=a&tags=b&q=hi",FIELDS,defaults={"page":1,"active":True},constraints=RULES) == {"page":1,"active":True,"tags":["a","b"],"q":"hi"}
    assert query_constrained("page=4",FIELDS,defaults={"page":1},constraints=RULES)["page"] == 4

@pytest.mark.parametrize("query", ["page=0","page=51","tags=a&tags=a&tags=b","tags=c","q=x","page=1&page=2","unexpected=1"])
def test_invalid_inputs(query):
    with pytest.raises(ValueError):
        query_constrained(query,FIELDS,constraints=RULES)

@pytest.mark.parametrize("options", [{"defaults":{"page":0},"constraints":RULES},{"required":["page"],"defaults":{"page":1}},{"constraints":{"page":{"minimum":3,"maximum":1}}},{"constraints":{"tags":{"choices":[1]}}},{"constraints":{"active":{"min_length":2}}}])
def test_invalid_contract(options):
    with pytest.raises(ValueError):
        query_constrained("",FIELDS,**options)
