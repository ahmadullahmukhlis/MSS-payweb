import json
from sqlalchemy import select
from .agents import VectorRecord
def export_collection(db,collection,*,actor,authorize,max_records=1000,max_bytes=1048576):
    if authorize(actor,collection,"export") is not True:raise PermissionError("Collection unavailable")
    if type(max_records) is not int or not 1<=max_records<=10000 or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid export budget")
    result=[]
    total=0
    with db.transaction() as s:
        rows=s.scalars(select(VectorRecord).where(VectorRecord.collection==collection).order_by(VectorRecord.key).limit(max_records+1))
        for row in rows:
            if len(result)>=max_records:raise ValueError("Record budget exceeded")
            item={"id":row.key,"text":row.text,"vector":json.loads(row.vector)}
            total+=len(json.dumps(item,ensure_ascii=False,allow_nan=False).encode())
            if total>max_bytes:raise ValueError("Export exceeds budget")
            result.append(item)
    return result
