def subscription_event(identity,customer,status,*,event_id,created,kind="customer.subscription.updated"):
    if kind not in ("customer.subscription.created","customer.subscription.updated","customer.subscription.deleted"):raise ValueError("Invalid event kind")
    if type(created) is not int or created<0:raise ValueError("Invalid event timestamp")
    if any(not isinstance(v,str) or not v for v in (identity,customer,status,event_id)):raise ValueError("Invalid fixture identity")
    return {"id":event_id,"type":kind,"created":created,"data":{"object":{"id":identity,"customer":customer,"status":status}}}
