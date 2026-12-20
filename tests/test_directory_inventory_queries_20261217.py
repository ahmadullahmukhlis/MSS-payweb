import pytest
from pyweb import storage_directory_manifest_pagination as m
class Storage:
    def files(self,directory=None):return ["a.txt","b.csv","c.txt"]
    def metadata(self,name):return {"size":len(name)}
def storage():return Storage()

def test_inventory_names():
    assert m.inventory_names(storage())==("a.txt","b.csv","c.txt")

def test_filtered_names():
    assert m.filtered_names(storage(),suffix=".txt")==("a.txt","c.txt")

def test_inventory_count():
    assert m.inventory_count(storage(),suffix=".txt")==2

def test_inventory_exists():
    assert m.inventory_exists(storage(),"a.txt")

def test_inventory_metadata():
    assert m.inventory_metadata(storage(),["a.txt"])[0]["name"]=="a.txt"

def test_filtered_page():
    assert m.filtered_page(storage(),limit=1,suffix=".txt")["next_cursor"]=="a.txt"

def test_inventory_size():
    assert m.inventory_size(storage(),suffix=".txt")==10

def test_extension_counts():
    assert m.extension_counts(storage())=={".txt":2,".csv":1}

def test_largest_files():
    assert m.largest_files(storage(),limit=1)[0]["name"]=="a.txt"

def test_inventory_summary():
    assert m.inventory_summary(storage())["bytes"]==15
