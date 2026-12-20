import pytest
from pyweb import ai_agent_tool_output_projection as m
from pydantic import BaseModel,ConfigDict
class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    count:int
def allow(*a):return True

def test_validate_fields():
    with pytest.raises(ValueError):m.validate_fields(["__proto__"])

def test_validate_output_budget():
    with pytest.raises(ValueError):m.validate_output_budget(True)

def test_project_output():
    assert m.project_output({"a":1,"secret":2},["a"])=={"a":1}

def test_projection_report():
    assert m.projection_report({"a":1},["a"])["bytes"]==7

def test_project_rows():
    with pytest.raises(ValueError):m.project_rows([{"a":1},{"a":2}],["a"],max_items=1)

def test_projection_handler():
    assert m.projection_handler(lambda a:{"a":a},["a"])(1)=={"a":1}

def test_strict_projected_tool():
    t=m.strict_projected_tool(Args,lambda a:{"count":a.count,"hidden":1},allow,fields=["count"]);assert t.invoke({"count":2},None)=={"count":2}

def test_row_projection_handler():
    assert m.row_projection_handler(lambda a:[{"a":a}],["a"])(1)==[{"a":1}]

def test_strict_row_tool():
    t=m.strict_row_tool(Args,lambda a:[{"count":a.count}],lambda *a:False,fields=["count"])
    with pytest.raises(PermissionError):t.invoke({"count":1},None)

def test_projection_changes():
    assert m.projection_changes(["a"],["b"])["removed"]==("a",)
