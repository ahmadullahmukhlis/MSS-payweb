from enum import Enum
from uuid import UUID
import pytest
from starlette.requests import Request
from fastapi import HTTPException
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb import bindings as b

class BindingExample(Model):
    __tablename__="binding_example_20261223b"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

class State(Enum):
    OPEN="open"

def request(value):
    return Request({"type":"http","path_params":{"x":value}})

def test_bindings():
    assert b.parameter_binding("x",int)(request("1"))==1
    assert b.integer_binding("x")(request("2"))==2
    assert b.uuid_binding("x")(request("123e4567-e89b-12d3-a456-426614174000"))==UUID("123e4567-e89b-12d3-a456-426614174000")
    assert b.text_binding("x")(request("abc"))=="abc"
    assert b.bounded_integer_binding("x",1,3)(request("2"))==2
    assert b.choice_binding("x",["open"])(request("open"))=="open"
    assert b.enum_values(State)==("open",)
    assert b.enum_catalog(State)=={"OPEN":"open"}
    assert b.mapped_key_names(BindingExample)==("id",)
    assert b.route_binding_catalog(BindingExample)=={"id":"int","name":"str"}
    with pytest.raises(HTTPException):
        b.bounded_integer_binding("x",1,3)(request("4"))
