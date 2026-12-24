import pytest
from pyweb.filesystem import Storage
from pyweb.storage_streaming_text import StreamingTextDisk,TextStreamPolicy

@pytest.fixture
def text(tmp_path):
    disk=Storage(tmp_path)
    disk.put("source", "one\r\n café\none\nlast".encode())
    return StreamingTextDisk(disk,policy=TextStreamPolicy(max_bytes=100,max_line_bytes=20,chunk_size=3))

def test_record_windows(text):
    assert text.line_at("source",2)==" café"
    assert text.head("source",2)==("one"," café")
    assert text.tail("source",2)==("one","last")
    assert text.window("source",2,2)==(" café","one")
    assert text.window("source",99,2)==()
    assert text.head("source",0)==()
    with pytest.raises(IndexError):text.line_at("source",5)
    with pytest.raises(ValueError):text.head("source",True)

def test_predicate_and_statistics(text):
    assert text.first_matching("source",lambda v:v.startswith(" "))==(2," café")
    assert text.first_matching("source",lambda v:False) is None
    assert text.count_matching("source",lambda v:v=="one")==2
    assert text.statistics("source")=={"lines":4,"characters":15,"payload_bytes":16,"longest_line_bytes":6}
    with pytest.raises(TypeError):text.count_matching("source",lambda v:1)

def test_transformations(text):
    text.map_to("source","mapped",str.upper)
    assert text.disk.get("mapped")=="ONE\n CAFÉ\nONE\nLAST\n".encode()
    text.unique_to("source","unique")
    assert text.disk.get("unique")=="one\n café\nlast\n".encode()
    text.reject_to("source","filtered",lambda v:v=="one")
    assert text.disk.get("filtered")==" café\nlast\n".encode()

def test_failed_transformation_preserves_existing_destination(text):
    text.disk.put("target",b"existing")
    with pytest.raises(ValueError):
        text.unique_to("source","target",maximum_keys=1,overwrite=True)
    assert text.disk.get("target")==b"existing"
    with pytest.raises(TypeError):
        text.map_to("source","target",lambda v:None,overwrite=True)
    assert text.disk.get("target")==b"existing"
