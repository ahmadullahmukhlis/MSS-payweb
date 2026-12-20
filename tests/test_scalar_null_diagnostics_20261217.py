import pytest
from pyweb import database_query_scalar_null_contract as m
from unittest.mock import patch

def test_scalar_state():
    assert m.scalar_state({"found":True,"value":None})=="null"

def test_scalar_exists():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":None}):assert m.scalar_exists(None,"x")

def test_scalar_default_missing():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":None}):assert m.scalar_default_missing(None,"x",3) is None

def test_scalar_default_null():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":None}):assert m.scalar_default_null(None,"x",3)==3

def test_require_scalar():
    with patch.object(m,"scalar_or_missing",return_value={"found":False,"value":None}),pytest.raises(LookupError):m.require_scalar(None,"x")

def test_require_nonnull_scalar():
    with patch.object(m,"require_scalar",return_value=None),pytest.raises(ValueError):m.require_nonnull_scalar(None,"x")

def test_scalar_matches():
    with patch.object(m,"scalar_or_missing",return_value={"found":False,"value":None}):assert not m.scalar_matches(None,"x",None)

def test_scalar_is_null():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":None}):assert m.scalar_is_null(None,"x")

def test_scalar_report():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":0}):assert m.scalar_report(None,"x")["state"]=="value"

def test_map_scalar():
    with patch.object(m,"scalar_or_missing",return_value={"found":True,"value":2}):assert m.map_scalar(None,"x",lambda x:x*2)==4
