from pyweb.queue_handler_middleware_pipeline import JobPipeline

def test_pipeline():
    calls=[]
    def first(payload,next_handler):
        calls.append("before")
        result=next_handler(payload+1)
        calls.append("after")
        return result
    assert JobPipeline(lambda p:p*2,[first])(3)==8
    assert calls==["before","after"]
