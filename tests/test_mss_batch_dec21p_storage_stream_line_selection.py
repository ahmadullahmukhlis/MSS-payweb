from pyweb.filesystem import Storage
import pytest

@pytest.fixture
def s(tmp_path):
    storage=Storage(tmp_path)
    storage.put_lines('records.txt',['alpha','beta','alpha','gamma'])
    return storage

def test_line_slice(s):
    assert s.line_slice('records.txt',1,3)==['beta','alpha']

def test_line_head(s):
    assert s.line_head('records.txt',2)==['alpha','beta']

def test_line_tail(s):
    assert s.line_tail('records.txt',2)==['alpha','gamma']

def test_find_line(s):
    assert s.find_line('records.txt',lambda x:x=='beta')==(1,'beta')

def test_has_line(s):
    assert s.has_line('records.txt','gamma')

def test_matching_lines(s):
    assert s.matching_lines('records.txt',lambda x:x=='alpha')==((0,'alpha'),(2,'alpha'))

def test_line_count_matching(s):
    assert s.line_count_matching('records.txt',lambda x:x=='alpha')==2

def test_line_batches(s):
    assert list(s.line_batches('records.txt',3))==[('alpha','beta','alpha'),('gamma',)]

def test_json_line_at(s):
    assert (s.put_json_lines('data.jsonl',[{'x':1},{'x':2}]),s.json_line_at('data.jsonl',1))[1]=={'x':2}

def test_line_inventory(s):
    assert s.line_inventory('records.txt')=={'count':4,'blank':0,'longest_bytes':5}

def test_invalid_selection(s):
    with pytest.raises(ValueError): s.line_slice('records.txt',3,2)
    with pytest.raises(ValueError): s.line_inventory('records.txt',max_lines=1)
