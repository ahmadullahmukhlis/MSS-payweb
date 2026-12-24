import asyncio
from types import SimpleNamespace
import pytest
from pyweb.mcp_client import Tools

class Tool:
    def __init__(self,name,description=""):
        self.name=name
        self.description=description
    def model_dump(self,**kwargs):
        return {"name":self.name,"description":self.description}

class Session:
    def __init__(self,pages):
        self.pages=pages
        self.calls=[]
    async def list_tools(self,cursor=None):
        self.calls.append(cursor)
        names,next_cursor=self.pages[cursor]
        return SimpleNamespace(tools=names,nextCursor=next_cursor)

def test_multi_page_allowlist_and_order():
    session=Session({None:([Tool("hidden"),Tool("read")],"next"),"next":([Tool("search")],None)})
    result=asyncio.run(Tools(session,["read","search"]).inventory())
    assert [r["name"] for r in result]==["read","search"]
    assert session.calls==[None,"next"]

@pytest.mark.parametrize("pages,options",[
    ({None:([Tool("read")],"next"),"next":([Tool("read")],None)},{}),
    ({None:([Tool("read")],"next"),"next":([Tool("hidden")],"next")},{}),
    ({None:([Tool("read")],"next")},{"max_pages":1}),
    ({None:([Tool("hidden"),Tool("read")],None)},{"max_tools":1}),
    ({None:([Tool("read")],"" )},{}),
])
def test_reject_incomplete_or_invalid_inventory(pages,options):
    with pytest.raises(ValueError):
        asyncio.run(Tools(Session(pages),["read"]).inventory(**options))

def test_result_budget():
    with pytest.raises(ValueError):
        asyncio.run(Tools(Session({None:([Tool("read","x"*100)],None)}),["read"],max_bytes=64).inventory())

def test_deadline():
    class Slow:
        async def list_tools(self):
            await asyncio.sleep(10)
    with pytest.raises(TimeoutError):
        asyncio.run(Tools(Slow(),["read"]).inventory(timeout=.01))
