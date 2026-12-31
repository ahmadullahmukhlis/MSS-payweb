import pytest
from pyweb.redis_job_queue import RedisQueue


class Client:
    def __init__(self, result):
        self.result = result

    def eval(self, *args):
        return self.result


@pytest.mark.parametrize("result", [[1, 2], [1, 2, 3, 4, 5], [1, -2, 3, 4], [True, 2, 3, 4], ["1", 2, 3, 4]])
def test_invalid_queue_statistics(result):
    with pytest.raises(RuntimeError, match="Invalid Redis statistics"):
        RedisQueue(Client(result)).stats()


def test_valid_queue_statistics():
    assert RedisQueue(Client([1, 2, 3, 6])).stats() == {
        "pending": 1, "running": 2, "terminal": 3, "total": 6,
    }
