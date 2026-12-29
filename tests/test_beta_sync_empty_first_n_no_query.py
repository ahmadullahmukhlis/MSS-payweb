import pytest
from pyweb.database import Query


def test_empty_first_n_does_not_access_session():
    assert Query.first_n(object(), 0) == []
    for count in (-1, True, 10001):
        with pytest.raises(ValueError, match="Invalid row count"):
            Query.first_n(object(), count)


@pytest.mark.parametrize("broken", [False, True])
def test_get_closes_scalar_result(broken):
    class Result:
        closed = False
        def unique(self):
            return self
        def __iter__(self):
            yield 1
            if broken:
                raise RuntimeError("read failed")
        def close(self):
            self.closed = True
    result = Result()
    class Session:
        def scalars(self, statement):
            return result
    class FakeQuery:
        session = Session()
        def _select(self):
            return None
    if broken:
        with pytest.raises(RuntimeError, match="read failed"):
            Query.get(FakeQuery())
    else:
        assert Query.get(FakeQuery()) == [1]
    assert result.closed
