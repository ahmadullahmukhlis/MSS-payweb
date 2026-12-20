import io
import json
from pyweb.cli_tables import render_table, route_records, migration_records, show_records

def test_route_filters():
    rows=[("GET,HEAD","/products","products.index"),("POST","/products","products.store")]
    assert route_records(rows,method="head",path="products")==[{"Method":"GET,HEAD","URI":"/products","Name":"products.index"}]

def test_pending_migrations():
    assert migration_records([("one",True),("two",False)],pending=True)==[{"Migration":"two","Status":"Pending"}]

def test_table_wrap_and_controls():
    output=render_table(("Method","URI"),[("GET","/very-long-"+("path"*20)+"\x1b")],width=35)
    assert "\x1b" not in output
    assert max(map(len,output.splitlines()))<=35

def test_empty_and_json_output():
    stream=io.StringIO()
    show_records("Routes",("Method","URI"),[],stream=stream)
    assert "Total: 0" in stream.getvalue()
    stream=io.StringIO()
    show_records("Routes",("Method","URI"),[{"Method":"GET","URI":"/"}],as_json=True,stream=stream)
    assert json.loads(stream.getvalue())==[{"Method":"GET","URI":"/"}]
