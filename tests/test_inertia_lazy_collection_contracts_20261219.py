import pytest
from pyweb import inertia_lazy_prop_item_budget as m
def loader():return iter([1,2,3])

def test_validate_budget():
    with pytest.raises(ValueError):m.validate_budget(True)

def test_collect_items():
    with pytest.raises(ValueError):m.collect_items(loader,max_items=2)

def test_mapped_prop():
    assert m.mapped_prop(loader,lambda n:n*2).value()==[2,4,6]

def test_filtered_prop():
    assert m.filtered_prop(loader,lambda n:n>1).value()==[2,3]

def test_unique_prop():
    assert m.unique_prop(lambda:[1,1,2],lambda n:n).value()==[1,2]

def test_window_prop():
    assert m.window_prop(loader,offset=1,limit=1).value()==[2]

def test_counted_prop():
    assert m.counted_prop(loader).value()["count"]==3

def test_required_prop():
    with pytest.raises(ValueError):m.required_prop(lambda:[]).value()

def test_json_budget_prop():
    with pytest.raises(ValueError):m.json_budget_prop(loader,max_bytes=1).value()

def test_grouped_prop():
    assert m.grouped_prop(loader,lambda n:str(n%2)).value()=={"1":[1,3],"0":[2]}
