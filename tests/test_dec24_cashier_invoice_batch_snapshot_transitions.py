import pytest
from sqlalchemy import event
from pyweb.database import Database
from pyweb.billing_invoice_state_machine import InvoiceStates,InvoiceLifecycle

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"invoices.db"))
    InvoiceLifecycle.__table__.create(db.engine)
    svc=InvoiceStates(db)
    for i in ("a","b","c"):svc.create(i)
    yield svc
    db.engine.dispose()

def test_single_read_plan_and_grouped_updates(service):
    calls=[]
    def observe(conn,cursor,sql,parameters,context,executemany):
        if (conn.dialect.name=="sqlite"
                and context.execution_options.get("_pyweb_internal_sqlite_begin") is True
                and sql.strip().upper() in ("BEGIN","BEGIN DEFERRED","BEGIN IMMEDIATE","BEGIN EXCLUSIVE")):
            return
        calls.append(sql)

    event.listen(service.db.engine,"before_cursor_execute",observe)
    try:
        plan=service.invoice_batch_plan({"a":"open","b":"open","c":"void"})
        assert len(calls)==1 and calls[0].lstrip().upper().startswith("SELECT")
        calls.clear()
        assert service.apply_batch(plan)==3
        assert len(calls)==2 and all(sql.lstrip().upper().startswith("UPDATE") for sql in calls)
    finally:event.remove(service.db.engine,"before_cursor_execute",observe)
    assert service.state_inventory(["b","a","c"])=={"b":("open",1),"a":("open",1),"c":("void",1)}

def test_stale_batch_rolls_back(service):
    plan=service.invoice_batch_plan({"a":"open","b":"void"})
    assert service.transition("b","draft","open",0)
    assert service.invoice_batch_stale(plan)==("b",)
    with pytest.raises(RuntimeError):service.apply_batch(plan)
    assert service.get("a")==("draft",0)

def test_missing_and_invalid_inventory(service):
    assert service.state_inventory(["missing","a"])=={"missing":None,"a":("draft",0)}
    with pytest.raises(LookupError):service.invoice_batch_plan({"missing":"open"})
    with pytest.raises(ValueError):service.state_inventory(["a","a"])
