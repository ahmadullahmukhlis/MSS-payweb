import pytest
from pyweb.filesystem import Storage


def test_json_lines_node_limits_on_read_and_write(tmp_path):
    storage = Storage(tmp_path)
    storage.put_json_lines("data", [[1,2]], max_nodes=3)
    with pytest.raises(ValueError, match="node budget"):
        storage.put_json_lines("data", [[1,2,3]], max_nodes=3)
    assert storage.get_json_lines("data", max_nodes=3) == [[1,2]]
    with pytest.raises(ValueError, match="node budget"):
        storage.get_json_lines("data", max_nodes=2)
