import pytest
from pyweb.database import Database
from pyweb.ai_agent_readonly_query_tool import lookup_tool
def test_lookup():
    calls=[]
    def load(s,i):
        calls.append(i)
        return {"id":i,"private":"hidden"}
    tool=lookup_tool(Database("sqlite://"),load,lambda c,i:c==i,fields=["id"])
    with pytest.raises(PermissionError):tool.invoke({"identity":"other"},"mine")
    assert not calls
    assert tool.invoke({"identity":"mine"},"mine")=={"id":"mine"}
