import pytest
from pyweb.queue import Queue

def test_group_payloads_fail_before_opening_transaction():
    q=Queue(None);q.register("work",lambda p:None)
    for submit in (q.batch,q.chain):
        for jobs in ([("work",float("nan"))],[("work","x"*1048576)],[("work","x"*900000)]*19):
            with pytest.raises(ValueError):submit(jobs)
