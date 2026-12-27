from pyweb import database_transaction_savepoint_batch as batch

def test_authorized_retry_snapshot(monkeypatch):
    items=[{"value":1},{"value":2}]
    results=[{"index":0,"accepted":True},{"index":1,"accepted":False}]
    def authorize(actor,index,item):
        item["value"]=99
        items[1]["value"]=88
        results[1]["accepted"]=True
        return True
    def process(s,rows,handler,**options):
        assert rows==[{"value":2}]
        return [{"index":0,"accepted":True}]
    monkeypatch.setattr(batch,"process_batch",process)
    assert batch.retry_authorized_batch(None,items,results,lambda *a:None,actor="owner",authorize=authorize)==[{"index":1,"accepted":True}]
