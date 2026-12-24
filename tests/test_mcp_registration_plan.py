from itertools import repeat
import pytest
from pyweb.mcp_server import Tool,Resource,Prompt,registration_plan,registration_inventory,create_server

def test_inventory_without_sdk():
    source=[Tool("read",lambda:1,"Read")]
    plan=registration_plan("example",tools=source,resources=[Resource("docs://intro",lambda:"hi")],
                           prompts=[Prompt("help",lambda:"hi")])
    source.clear()
    assert registration_inventory(plan)=={"name":"example","tools":({"name":"read","description":"Read"},),
        "resources":("docs://intro",),"prompts":("help",)}
    with pytest.raises(TypeError):plan["tools"]=()

def test_bounded_iterators_and_shared_capacity():
    with pytest.raises(ValueError,match="limit"):
        create_server("example",tools=repeat(Tool("read",lambda:1)))
    tools=[Tool("tool_"+str(i),lambda:1) for i in range(99)]
    with pytest.raises(ValueError,match="limit"):
        registration_plan("example",tools=tools,resources=[Resource("docs://a",lambda:1)],
                          prompts=[Prompt("help",lambda:1)])
    assert len(registration_plan("example",tools=tools,prompts=[Prompt("help",lambda:1)])["tools"])==99

@pytest.mark.parametrize("description",[None,"x"*4097,"unsafe\x00"])
def test_invalid_descriptions(description):
    with pytest.raises(ValueError):registration_plan("example",tools=[Tool("read",lambda:1,description)])
