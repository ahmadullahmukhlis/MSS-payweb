from .agent_tools import AgentTool
from pydantic import BaseModel,ConfigDict,Field
class LookupInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    identity:str=Field(min_length=1,max_length=128)
def lookup_tool(db,loader,authorize,*,fields):
    names=tuple(fields)
    if not names or any(not isinstance(n,str) or not n for n in names) or not callable(loader) or not callable(authorize):raise ValueError("Invalid lookup configuration")
    def read(data):
        with db.transaction() as s:
            row=loader(s,data.identity)
            return None if row is None else {name:row[name] for name in names}
    return AgentTool(LookupInput,read,lambda context,data:authorize(context,data.identity) is True,"Read approved fields of one authorized record")
