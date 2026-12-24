from pyweb.event_schema_versions import EventSchemaVersions,upgrade_event_batch,upgrade_validated_event,event_upgrade_authorized

def document():
    return {"name":"order","version":1,"payload":{"amount":1}}

def test_batch_keeps_original_migrations_and_targets():
    registry=EventSchemaVersions()
    targets={"order":2}
    def step(payload):
        registry.replace("order",1,lambda p:{"amount":999})
        targets["order"]=1
        return {"amount":payload["amount"]+1}
    registry.register("order",1,step)
    result=upgrade_event_batch(registry,[document(),document()],targets)
    assert [row["payload"] for row in result]==[{"amount":2},{"amount":2}]
    assert [row["version"] for row in result]==[2,2]

def test_validated_migration_does_not_switch_validator():
    registry=EventSchemaVersions()
    validators={("order",1):lambda p:True,("order",2):lambda p:p["amount"]==2}
    def step(payload):
        validators[("order",2)]=lambda p:False
        return {"amount":2}
    registry.register("order",1,step)
    assert upgrade_validated_event(registry,document(),2,validators)["payload"]=={"amount":2}

def test_authorized_target_and_payload_snapshot():
    registry=EventSchemaVersions()
    registry.register("order",1,lambda p:{"amount":p["amount"]+1})
    row=document();targets={"order":2}
    def policy(actor,name,target):
        targets["order"]=1
        row["payload"]["amount"]=999
        registry.replace("order",1,lambda p:{"amount":1000})
        return True
    result=event_upgrade_authorized(registry,[row],targets,actor="operator",authorize=policy)
    assert result==({"name":"order","version":2,"payload":{"amount":2}},)

def test_trace_keeps_original_step_snapshot():
    registry=EventSchemaVersions()
    def step(p):
        registry.replace("order",2,lambda p:{"amount":1000})
        return {"amount":2}
    registry.register("order",1,step)
    registry.register("order",2,lambda p:{"amount":3})
    assert registry.upgrade_trace("order",{"amount":1},1,3)[-1]["payload"]=={"amount":3}
