import pytest
from pyweb.queue_deadletter_inspection import DeadLetters

def test_replay():
    class Q:
        def retry(self,id):return id==2
    letters=DeadLetters(Q())
    assert letters.replay([2,3,2])=={2:True,3:False}
    with pytest.raises(ValueError):letters.replay([])
    with pytest.raises(ValueError):letters.list(limit=201)
