from pyweb.queue_job_group_operator_summary import group_summary
def test_summary():
    class Queue:
        def group_status(self,group):
            return {"id":group,"total":2,"counts":{"done":1,"pending":1},"complete":False,"has_failures":False,"cancelled":0,"finished":False}
    group="a"*32
    assert group_summary(Queue(),group,actor=1,authorize=lambda a,g:False) is None
    assert group_summary(Queue(),group,actor=1,authorize=lambda a,g:True)["total"]==2
