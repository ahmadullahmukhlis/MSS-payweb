from pyweb.scheduler_dependency_readiness import guarded_task
def test_readiness():
    calls=[]
    task=guarded_task(lambda:calls.append("run"),[lambda:False],on_skip=lambda:calls.append("skip"))
    task()
    assert calls==["skip"]
    guarded_task(lambda:calls.append("run"),[lambda:True])()
    assert calls==["skip","run"]
