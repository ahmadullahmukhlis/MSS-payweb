from pyweb.csv_import_admission import *
import io
import pytest
@pytest.fixture
def tmp_path_file(tmp_path):
    (tmp_path/'sample.csv').write_text('id\n1\n')
    return tmp_path

def test_admit_csv_bytes():
    assert admit_csv_bytes(b"id,name\n1,A\n",header=["id","name"])==[{"id":"1","name":"A"}]

def test_admit_csv_stream():
    assert admit_csv_stream(io.BytesIO(b"id\n1\n"),header=["id"])==[{"id":"1"}]

def test_admit_csv_file(tmp_path_file):
    assert admit_csv_file(tmp_path_file/"sample.csv",header=["id"])==[{"id":"1"}]

def test_csv_integer():
    assert csv_integer("-10")==-10

def test_csv_decimal():
    assert str(csv_decimal("1.25"))=="1.25"

def test_csv_boolean():
    assert csv_boolean("false") is False

def test_csv_iso_date():
    assert csv_iso_date("2026-12-23").year==2026

def test_admit_typed_csv():
    assert admit_typed_csv("id\n2\n",header=["id"],parsers={"id":csv_integer})==[{"id":2}]

def test_admit_unique_csv():
    assert admit_unique_csv("id\n1\n2\n",header=["id"],keys=["id"])[1]["id"]=="2"

def test_admit_validated_csv():
    assert admit_validated_csv("id\n1\n",header=["id"],validator=lambda row:row["id"]=="1")==[{"id":"1"}]
