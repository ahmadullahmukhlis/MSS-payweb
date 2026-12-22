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

def export_collection_name(collection):
    if not isinstance(collection,str) or not 1<=len(collection)<=120 or not collection.isprintable() or not collection.strip():raise ValueError("Invalid collection")
    return collection

def export_envelope(collection,rows,*,dimension,max_bytes=1048576):
    collection=export_collection_name(collection)
    rows=require_dimensions(rows,dimension)
    raw=export_json(rows,max_bytes=max_bytes)
    return {"version":1,"collection":collection,"dimension":dimension,"count":len(rows),"sha256":export_digest(rows,max_bytes=max_bytes),"records":json.loads(raw)}

def export_verify_envelope(envelope,*,collection=None,max_bytes=1048576):
    import hmac
    if not isinstance(envelope,dict) or set(envelope)!={"version","collection","dimension","count","sha256","records"} or type(envelope["version"]) is not int or envelope["version"]!=1 or type(envelope["count"]) is not int:raise ValueError("Invalid envelope")
    if collection is not None and envelope["collection"]!=collection:raise PermissionError("Collection mismatch")
    current=export_envelope(envelope["collection"],envelope["records"],dimension=envelope["dimension"],max_bytes=max_bytes)
    if current["count"]!=envelope["count"] or not isinstance(envelope["sha256"],str) or not envelope["sha256"].isascii() or not hmac.compare_digest(current["sha256"],envelope["sha256"]):raise ValueError("Export integrity mismatch")
    return current

def export_envelope_json(envelope,*,max_bytes=1048576):
    row=export_verify_envelope(envelope,max_bytes=max_bytes)
    raw=json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>max_bytes:raise ValueError("Envelope budget exceeded")
    return raw

def export_envelope_load(raw,*,collection=None,max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864 or not isinstance(raw,str) or len(raw.encode())>max_bytes:raise ValueError("Invalid envelope budget")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("Duplicate key")
            result[k]=v
        return result
    return export_verify_envelope(json.loads(raw,object_pairs_hook=unique),collection=collection,max_bytes=max_bytes)

def export_envelope_report(envelope,**options):
    row=export_verify_envelope(envelope,**options)
    return {k:row[k] for k in ("collection","dimension","count","sha256")}

def export_envelope_diff(previous,current):
    a,b=map(export_verify_envelope,(previous,current))
    if a["collection"]!=b["collection"] or a["dimension"]!=b["dimension"]:raise ValueError("Incompatible export")
    x,y=({r["id"]:r for r in v["records"]} for v in (a,b))
    return {"added":tuple(sorted(y.keys()-x.keys())),"removed":tuple(sorted(x.keys()-y.keys())),"changed":tuple(sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]))}

def export_envelope_select(envelope,identities):
    row=export_verify_envelope(envelope)
    if not isinstance(identities,(list,tuple)) or len(set(identities))!=len(identities) or not set(identities)<=set(export_ids(row["records"])):raise ValueError("Invalid selection")
    return export_envelope(row["collection"],[r for r in row["records"] if r["id"] in identities],dimension=row["dimension"])

def export_envelope_authorized(db,collection,*,actor,authorize,dimension,max_records=1000,max_bytes=1048576):
    if actor is None or not callable(authorize):raise PermissionError("Export denied")
    collection=export_collection_name(collection)
    rows=export_collection(db,collection,actor=actor,authorize=authorize,max_records=max_records,max_bytes=max_bytes)
    return export_envelope(collection,rows,dimension=dimension,max_bytes=max_bytes)

def export_import_preflight(envelope,collection,existing_ids,*,dimension,allow_replace=False):
    row=export_verify_envelope(envelope,collection=collection)
    if row["dimension"]!=dimension or type(allow_replace) is not bool or not isinstance(existing_ids,(tuple,list,set,frozenset)) or len(existing_ids)>10000:raise ValueError("Invalid import policy")
    conflicts=tuple(k for k in export_ids(row["records"]) if k in existing_ids)
    if conflicts and not allow_replace:raise ValueError("Existing record conflict")
    return {"records":row["count"],"replacements":conflicts,"sha256":row["sha256"]}
