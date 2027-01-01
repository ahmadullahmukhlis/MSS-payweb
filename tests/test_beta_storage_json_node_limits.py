import pytest
from pyweb.filesystem import Storage


def test_storage_json_node_limits(tmp_path):
    storage = Storage(tmp_path)
    storage.put_json("data", {"a": [1]}, max_nodes=3)
    with pytest.raises(ValueError, match="node budget"):
        storage.put_json("data", {"a": [1, 2]}, max_nodes=3)
    assert storage.get_json("data", max_nodes=3) == {"a": [1]}
    with pytest.raises(ValueError, match="node budget"):
        storage.get_json("data", max_nodes=2)
    storage.put("lines", b'[1,2]\n')
    with pytest.raises(ValueError, match="node budget"):
        list(storage.iter_json_lines("lines", max_nodes=2))
