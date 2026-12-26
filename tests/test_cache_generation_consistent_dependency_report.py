from pyweb.cache_generation_tracker import generation_dependency_report

def test_consistent_report():
    class Tracker:
        def __init__(self):self.calls=0
        def current_many(self,names):
            self.calls+=1
            return {"a":1,"b":2}
    tracker=Tracker()
    result=generation_dependency_report(tracker,{"plan":{"a":1,"b":1}})
    assert result=={"plan":{"current":False,"changed":("b",)}}
    assert tracker.calls==1
