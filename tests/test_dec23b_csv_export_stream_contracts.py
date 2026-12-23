from pyweb.csv_export import *

def test_csv_text():
    assert csv_text([{"id":1}],["id"])=="id\r\n1\r\n"

def test_csv_bytes():
    assert csv_bytes([],["id"],bom=True).startswith(b"\xef\xbb\xbf")

def test_csv_response():
    assert csv_response([],["id"],"report.csv").headers["content-disposition"]=='attachment; filename="report.csv"'

def test_csv_project():
    assert list(csv_project([{"id":1,"secret":2}],["id"]))==[{"id":1}]

def test_csv_rename():
    assert list(csv_rename([{"id":1}],{"id":"ID"}))==[{"ID":1}]

def test_csv_transform():
    assert list(csv_transform([{"n":2}],{"n":lambda x:str(x*2)}))==[{"n":"4"}]

def test_csv_select():
    assert list(csv_select([{"n":1},{"n":2}],lambda r:r["n"]==2))==[{"n":2}]

def test_csv_bounded_records():
    assert csv_bounded_records([{"id":1}],maximum=1)==[{"id":1}]

def test_csv_export_digest():
    assert len(csv_export_digest([],["id"]))==64

def test_csv_write_atomic(tmp_path):
    assert csv_write_atomic(tmp_path/"export.csv",[],["id"])==4 and (tmp_path/"export.csv").read_bytes()==b"id\r\n"
