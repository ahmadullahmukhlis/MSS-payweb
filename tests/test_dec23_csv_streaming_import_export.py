import io
import pytest
from pyweb import csv_records as c


def source():
    return io.StringIO('id,name\r\n1,A\r\n2,"B\nC"\r\n', newline="")


def test_streaming_csv():
    assert list(c.iter_csv_rows(source())) == [["id","name"],["1","A"],["2","B\nC"]]
    rows = list(c.iter_csv_records(source()))
    assert rows == [{"id":"1","name":"A"},{"id":"2","name":"B\nC"}]
    assert list(c.csv_record_batches(source(), 1)) == [(rows[0],), (rows[1],)]
    target = io.StringIO(newline="")
    assert c.csv_write_stream(target, rows, ["id","name"]) == 2
    assert c.read_records(target.getvalue()) == rows
    target = io.StringIO(newline="")
    assert c.csv_safe_write_stream(target, [{"name":"=1+2"}], ["name"]) == 1
    assert c.read_records(target.getvalue()) == [{"name":"'=1+2"}]
    assert c.csv_stream_count(source()) == 2
    assert c.csv_stream_header(source()) == ("id","name")
    target = io.StringIO(newline="")
    assert c.csv_stream_project(source(), target, ["name"]) == 2
    assert c.read_records(target.getvalue()) == [{"name":"A"},{"name":"B\nC"}]
    assert c.csv_stream_validate(source(), lambda row: row["id"] == "1") == (2,)
    target = io.StringIO(newline="")
    assert c.csv_stream_filter(source(), target, ["id"], lambda row: row["id"] == "2") == 1
    assert c.read_records(target.getvalue()) == [{"id":"2"}]
    with pytest.raises(ValueError):
        list(c.iter_csv_records(source(), maximum_records=1))
    with pytest.raises(ValueError):
        list(c.iter_csv_records(io.StringIO("a,b\n1\n")))
    with pytest.raises(ValueError):
        c.csv_write_stream(io.StringIO(), rows, ["id"], maximum_records=1)
