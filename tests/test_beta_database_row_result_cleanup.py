from contextlib import contextmanager
import pytest
from pyweb.database import Database


@pytest.mark.parametrize("broken", [False, True])
def test_rows_closes_result_on_success_and_conversion_failure(broken):
    class Result:
        closed = False
        def __iter__(self):
            yield None if broken else {"id": 1}
        def close(self):
            self.closed = True
    result = Result()
    class Session:
        def execute(self, statement, parameters):
            class Execution:
                def mappings(self):
                    return result
            return Execution()
    class Facade:
        @contextmanager
        def transaction(self):
            yield Session()
    if broken:
        with pytest.raises(TypeError):
            Database.rows(Facade(), "statement")
    else:
        assert Database.rows(Facade(), "statement") == [{"id": 1}]
    assert result.closed
