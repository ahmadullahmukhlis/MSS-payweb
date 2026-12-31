import pytest
from pyweb.redis_job_queue import RedisQueue


class Client:
    def __init__(self, result):
        self.result = result

    def eval(self, *args):
        return self.result


@pytest.mark.parametrize("result", [True, False, "1", None, 2, -1])
def test_invalid_mutation_response(result):
    queue = RedisQueue(Client(result))
    with pytest.raises(RuntimeError, match="Invalid Redis mutation response"):
        queue.cancel("a" * 32)
    with pytest.raises(RuntimeError, match="Invalid Redis mutation response"):
        queue.retry("a" * 32, confirmed=True)


@pytest.mark.parametrize("result", [0, 1])
def test_valid_mutation_response(result):
    queue = RedisQueue(Client(result))
    assert queue.cancel("a" * 32) is bool(result)
    assert queue.retry("a" * 32, confirmed=True) is bool(result)
