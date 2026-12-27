import pytest
from pyweb.http_csv_client import *
def policy(**kw):return CsvImportPolicy(("id","name"),**kw)
def test_parse():assert parse_csv_import(b"id,name\n1,A\n",policy())==({"id":"1","name":"A"},)
def test_parser():assert parse_csv_import(b"id,name\n1,A\n",policy(),parsers={"id":int})[0]["id"]==1
def test_validator():
    with pytest.raises(ValueError):parse_csv_import(b"id,name\n1,A\n",policy(),validator=lambda r:False)
def test_duplicate():
    with pytest.raises(ValueError):parse_csv_import(b"id,name\n1,A\n1,B\n",policy(unique_keys=("id",)))
def test_chunks():assert len(parse_csv_chunks([b"id,name\n",b"1,A\n"],policy()))==1
def test_index():assert csv_import_index([{"id":"1","name":"A"}],policy(unique_keys=("id",)))[("1",)]["name"]=="A"
def test_index_required():
    with pytest.raises(ValueError):csv_import_index([],policy())
def test_bad_parser():
    with pytest.raises(ValueError):parse_csv_import(b"",policy(),parsers={"bad":int})
def test_type():
    with pytest.raises(TypeError):parse_csv_import("id,name",policy())
def test_index_duplicate():
    with pytest.raises(ValueError):csv_import_index([{"id":"1","name":"A"}]*2,policy(unique_keys=("id",)))
