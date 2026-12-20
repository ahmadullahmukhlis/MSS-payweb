import pytest
import json
from pyweb import database_transactional_chunk_insert as m
from unittest.mock import patch
from types import SimpleNamespace
class Model:
    def __init__(self,**values):self.values=values
def mapper():return SimpleNamespace(column_attrs={"id":None,"name":None})

def test_validate_row_budget():
    with pytest.raises(ValueError):
        m.validate_row_budget(True)

def test_mapped_fields():
    with patch.object(m,"inspect",return_value=mapper()):assert m.mapped_fields(Model)==("id","name")

def test_validate_fields():
    with patch.object(m,"inspect",return_value=mapper()),pytest.raises(ValueError):m.validate_fields(Model,["secret"])

def test_prepare_rows():
    with patch.object(m,"inspect",return_value=mapper()):assert m.prepare_rows(Model,[{"id":1}],allowed=["id"],required=["id"])==({"id":1},)

def test_row_field_counts():
    assert m.row_field_counts([{"id":1},{"id":2,"name":"x"}])=={"id":2,"name":1}

def test_require_unique_field():
    with pytest.raises(ValueError):
        m.require_unique_field([{"id":1},{"id":1}],"id")

def test_prepare_insert_report():
    with patch.object(m,"inspect",return_value=mapper()):assert m.prepare_insert_report(Model,[{"id":1}],allowed=["id"])["count"]==1

def test_insert_checked():
    with pytest.raises(RuntimeError):
        m.insert_checked(SimpleNamespace(in_transaction=lambda:False),Model,[],allowed=["id"])

def test_insert_unique_rows():
    with patch.object(m,"inspect",return_value=mapper()),pytest.raises(ValueError):m.insert_unique_rows(None,Model,[{"id":1},{"id":1}],allowed=["id"],key="id")

def test_insert_report():
    with patch.object(m,"insert_checked",return_value=[Model(id=1)]):assert m.insert_report(None,Model,[],allowed=["id"])["inserted"]==1
