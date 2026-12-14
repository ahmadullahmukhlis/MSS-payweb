import json,math
from sqlalchemy import select
from .agents import VectorRecord
def audit_vectors(index,*,limit=1000):
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid audit limit")
    with index.db.transaction() as s:
        rows=list(s.execute(select(VectorRecord.key,VectorRecord.vector).where(VectorRecord.collection==index.collection).order_by(VectorRecord.key).limit(limit+1)))
    invalid=[]
    for key,raw in rows[:limit]:
        try:
            vector=json.loads(raw)
            if not isinstance(vector,list) or any(type(x) not in (int,float) or not math.isfinite(x) for x in vector):raise ValueError()
            index.normalize(vector)
        except (ValueError,TypeError,OverflowError,RecursionError):invalid.append(key)
    return {"checked":min(len(rows),limit),"invalid":invalid,"truncated":len(rows)>limit}
