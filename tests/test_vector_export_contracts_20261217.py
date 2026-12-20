import pytest
import json
from pyweb import ai_vector_collection_export as m
from unittest.mock import patch
def rows():return [{"id":"a","text":"x","vector":[1.,2.]},{"id":"b","text":"y","vector":[3.,4.]}]
def auth():return {"actor":"operator","authorize":lambda a,c,p:True}

def test_validate_export():
    with pytest.raises(ValueError):
        m.validate_export([rows()[0],rows()[0]])

def test_export_ids():
    assert m.export_ids(rows())==("a","b")

def test_dimension_counts():
    assert m.dimension_counts(rows())=={2:2}

def test_require_dimensions():
    with pytest.raises(ValueError):
        m.require_dimensions(rows(),3)

def test_export_json():
    with pytest.raises(ValueError):
        m.export_json(rows(),max_bytes=2)

def test_export_digest():
    assert len(m.export_digest(rows()))==64

def test_export_metadata():
    assert m.export_metadata(rows())[0]=={"id":"a","characters":1,"dimensions":2}

def test_export_report():
    assert m.export_report(rows())["records"]==2

def test_export_collection_json():
    with patch.object(m,"export_collection",return_value=rows()) as p:assert json.loads(m.export_collection_json(None,"c",**auth()))==rows();assert p.call_args.kwargs["actor"]=="operator"

def test_export_collection_report():
    with patch.object(m,"export_collection",return_value=rows()):assert m.export_collection_report(None,"c",**auth())["records"]==2
