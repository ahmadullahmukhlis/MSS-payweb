from pyweb.queue_worker_bounded_drain import drain
def test_drain():
    class Queue:
        def __init__(self):self.remaining=2
        def once(self):
            if not self.remaining:return False
            self.remaining-=1
            return True
    assert drain(Queue(),clock=lambda:0)=={"iterations":2,"reason":"idle"}
    assert drain(Queue(),max_iterations=1,clock=lambda:0)=={"iterations":1,"reason":"limit"}
