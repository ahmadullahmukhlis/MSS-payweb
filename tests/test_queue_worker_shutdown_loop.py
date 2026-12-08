from pyweb.queue_worker_shutdown_loop import work_until
def test_shutdown():
    class Queue:
        def __init__(self):self.calls=0
        def once(self):
            self.calls+=1
            return True
    queue=Queue()
    assert work_until(queue,lambda:queue.calls>=3)==3
