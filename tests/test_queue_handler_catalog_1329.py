from pyweb.queue import Queue

def test_handler_catalog_is_independent():
    queue=Queue(None)
    queue.register("plain",lambda payload:None)
    queue.register("context",lambda payload,ctx:None,with_context=True)
    catalog=queue.handler_catalog()
    assert catalog=={"plain":{"with_context":False},"context":{"with_context":True}}
    catalog["context"]["with_context"]=False
    assert queue.handler_catalog()["context"]["with_context"]
    queue.unregister("plain")
    assert "plain" not in queue.handler_catalog()
