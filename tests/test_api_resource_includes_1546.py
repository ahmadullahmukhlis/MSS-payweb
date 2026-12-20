import pytest
from pyweb.api_resource_includes import parse_includes,include_tree

def test_includes():
    allowed={"author","author.profile","comments"}
    assert parse_includes("",allowed)==()
    assert parse_includes("author, comments",allowed)==("author","comments")
    assert include_tree(("author","author.profile","comments"))=={"author":{"profile":{}},"comments":{}}
    with pytest.raises(ValueError): parse_includes("secret",allowed)
    with pytest.raises(ValueError): parse_includes("author,author",allowed)
    with pytest.raises(ValueError): parse_includes("author.profile",allowed,max_depth=1)
