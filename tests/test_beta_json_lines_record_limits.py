import pytest
from pyweb.json_serialization import strict_lines


def test_strict_lines_record_limits():
    assert strict_lines("\n[1,2]\n\ntrue", max_nodes=3) == [[1,2], True]
    with pytest.raises(ValueError, match="node budget"):
        strict_lines("[1,2]", max_nodes=2)
    with pytest.raises(ValueError, match="depth budget"):
        strict_lines("[[1]]", max_depth=1)
    with pytest.raises(ValueError):
        strict_lines("", max_nodes=False)
