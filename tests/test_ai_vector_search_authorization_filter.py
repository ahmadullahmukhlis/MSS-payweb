from pyweb.ai import VectorIndex
from pyweb.ai_vector_search_authorization_filter import AuthorizedSearch
def test_filter():
    index=VectorIndex(2)
    index.put("private",[1,0],"secret")
    index.put("public",[0,1],"visible")
    scoped=AuthorizedSearch(index,"guest",lambda principal,key:key=="public")
    assert [row["id"] for row in scoped.search([1,0],1)]==["public"]
