from sqlalchemy import select,func
from .agents import VectorRecord
def record_page(db,collection,*,authorize,actor,after="",limit=50):
    if authorize(actor,collection,"read") is not True:raise PermissionError("Collection unavailable")
    if not isinstance(collection,str) or not 1<=len(collection)<=120 or not isinstance(after,str) or len(after)>180 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid page")
    with db.transaction() as s:
        rows=list(s.execute(select(VectorRecord.key,func.length(VectorRecord.text)).where(VectorRecord.collection==collection,VectorRecord.key>after).order_by(VectorRecord.key).limit(limit+1)))
    items=[{"id":key,"characters":length} for key,length in rows[:limit]]
    return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}
