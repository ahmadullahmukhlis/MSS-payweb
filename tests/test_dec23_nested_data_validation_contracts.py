from pyweb.nested_data import *

def test_require_path_type():
    assert require_path_type({"a":1},"a",int)==1

def test_path_schema_report():
    assert path_schema_report({"a":1},{"a":str,"b":int})=={"missing":("b",),"invalid":("a",)}

def test_require_path_schema():
    assert require_path_schema({"a":1,"b":2},{"a":int})=={"a":1}

def test_filter_path_items():
    assert filter_path_items({"a":[1,2]},"a",lambda x:x==2)=={"a":[2]}

def test_map_path_items():
    assert map_path_items({"a":[1,2]},"a",lambda x:x*2)=={"a":[2,4]}

def test_insert_path_item():
    assert insert_path_item({"a":[1,3]},"a",1,2)=={"a":[1,2,3]}

def test_remove_path_item():
    assert remove_path_item({"a":[1,True,1]},"a",1)=={"a":[True]}

def test_sort_path_items():
    assert sort_path_items({"a":[3,1]},"a")=={"a":[1,3]}

def test_unique_path_items():
    assert unique_path_items({"a":[1,1,True]},"a")=={"a":[1,True]}

def test_path_defaults():
    assert path_defaults({"a":None},{"a":2,"b":3})=={"a":None,"b":3}
