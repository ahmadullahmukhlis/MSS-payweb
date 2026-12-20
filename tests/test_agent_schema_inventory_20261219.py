import pytest
from pyweb import ai_agent_tool_schema_complexity as m
from pydantic import BaseModel,ConfigDict
from types import SimpleNamespace
class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int
def tool():return m.AgentTool(Args,lambda a:a.count,lambda c,a:True)
def tools():return {"count":tool()}

def test_validate_limits():
    with pytest.raises(ValueError):m.validate_limits(128,True,10)

def test_schema_metrics():
    assert m.schema_metrics({"a":[1]})=={"nodes":3,"depth":3}

def test_tool_schema_report():
    assert m.tool_schema_report(tool())["bytes"]>0

def test_validate_tools():
    with pytest.raises(ValueError):m.validate_tools({"bad name":tool()})

def test_catalog_report():
    assert m.catalog_report(tools())["count"]==1

def test_require_catalog_budget():
    assert m.require_catalog_budget({})["count"]==0

def test_select_tools():
    assert list(m.select_tools(tools(),["count"]))==["count"]

def test_schema_digest():
    assert len(m.schema_digest(tool()))==64

def test_catalog_changes():
    assert m.catalog_changes({},tools())["added"]==("count",)

def test_complexity_bounded_agent():
    a=m.complexity_bounded_agent(SimpleNamespace(complete=lambda m:'{"answer":"ok"}'),tools());assert a.run("q")=="ok"
