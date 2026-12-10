from pydantic import BaseModel,ConfigDict
from pyweb.ai_agent_tool_output_projection import projected_tool
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:int
def test_projection():
    tool=projected_tool(Input,lambda data:{"id":data.id,"secret":"private"},lambda c,d:True,fields=["id"])
    assert tool.invoke({"id":3},None)=={"id":3}
