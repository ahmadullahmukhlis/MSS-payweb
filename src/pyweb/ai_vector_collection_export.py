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

def validate_export(rows,*,max_records=1000):
    import math
    if type(max_records) is not int or not 1<=max_records<=10000 or not isinstance(rows,(list,tuple)) or len(rows)>max_records:raise ValueError("Invalid export size")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","text","vector"} or not isinstance(row["id"],str) or not row["id"] or row["id"] in seen or not isinstance(row["text"],str) or not isinstance(row["vector"],list) or not 1<=len(row["vector"])<=65536:raise ValueError("Invalid export record")
        try:
            if any(type(v) not in (int,float) or not math.isfinite(v) for v in row["vector"]):raise ValueError("Invalid vector")
        except OverflowError:raise ValueError("Invalid vector") from None
        seen.add(row["id"])
    return rows

def export_ids(rows):
    return tuple(r["id"] for r in validate_export(rows,max_records=10000))

def dimension_counts(rows):
    from collections import Counter
    return dict(Counter(len(r["vector"]) for r in validate_export(rows,max_records=10000)))

def require_dimensions(rows,dimensions):
    if type(dimensions) is not int or not 1<=dimensions<=65536 or any(d!=dimensions for d in dimension_counts(rows)):raise ValueError("Vector dimensions differ")
    return rows

def export_json(rows,*,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid serialization budget")
    validate_export(rows,max_records=10000)
    encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
    chunks=[];size=0
    for chunk in encoder.iterencode(rows):
        size+=len(chunk.encode("utf-8"))
        if size>max_bytes:raise ValueError("Serialized export exceeds budget")
        chunks.append(chunk)
    return "".join(chunks)

def export_digest(rows,*,max_bytes=1048576):
    import hashlib
    return hashlib.sha256(export_json(rows,max_bytes=max_bytes).encode("utf-8")).hexdigest()

def export_metadata(rows):
    return tuple({"id":r["id"],"characters":len(r["text"]),"dimensions":len(r["vector"])} for r in validate_export(rows,max_records=10000))

def export_report(rows,*,max_bytes=1048576):
    data=export_json(rows,max_bytes=max_bytes)
    return {"records":len(rows),"bytes":len(data.encode("utf-8")),"dimensions":dimension_counts(rows)}

def export_collection_json(db,collection,*,actor,authorize,max_records=1000,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid export budget")
    rows=export_collection(db,collection,actor=actor,authorize=authorize,max_records=max_records,max_bytes=max_bytes)
    return export_json(rows,max_bytes=max_bytes)

def export_collection_report(db,collection,*,actor,authorize,max_records=1000,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid export budget")
    rows=export_collection(db,collection,actor=actor,authorize=authorize,max_records=max_records,max_bytes=max_bytes)
    return export_report(rows,max_bytes=max_bytes)

