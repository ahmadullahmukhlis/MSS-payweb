import pytest
import pyweb.ai_vector_collection_export as m
R=[{"id":"a","text":"A","vector":[1.0]}]
E=m.export_envelope("docs",R,dimension=1)
def test_name():assert m.export_collection_name("docs")=="docs"
def test_envelope():assert E["count"]==1
def test_verify():
    with pytest.raises(ValueError):m.export_verify_envelope({**E,"count":2})
def test_json():assert '"version":1' in m.export_envelope_json(E)
def test_load():assert m.export_envelope_load(m.export_envelope_json(E),collection="docs")==E
def test_report():assert "records" not in m.export_envelope_report(E)
def test_diff():assert m.export_envelope_diff(E,E)["changed"]==()
def test_select():assert m.export_envelope_select(E,[])["count"]==0
def test_auth():
    with pytest.raises(PermissionError):m.export_envelope_authorized(None,"docs",actor=None,authorize=lambda *_:True,dimension=1)
def test_preflight():
    with pytest.raises(ValueError):m.export_import_preflight(E,"docs",["a"],dimension=1)
