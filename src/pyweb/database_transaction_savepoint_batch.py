from sqlalchemy.exc import IntegrityError

def process_batch(session,items,handler,*,limit=100):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    prepared=[]
    for item in items:
        if len(prepared)>=limit:raise ValueError("Batch exceeds limit")
        prepared.append(item)
    session.flush()
    results=[]
    for index,item in enumerate(prepared):
        try:
            with session.begin_nested():
                handler(session,item)
                session.flush()
        except IntegrityError:results.append({"index":index,"accepted":False})
        else:results.append({"index":index,"accepted":True})
    return results
