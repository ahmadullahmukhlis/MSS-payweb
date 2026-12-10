from sqlalchemy import select,func
from .agents import VectorRecord
def collection_inventory(db,*,allowed,limit=100):
    names=tuple(dict.fromkeys(allowed))
    if type(limit) is not int or not 1<=limit<=1000 or len(names)>limit or any(not isinstance(n,str) or not 1<=len(n)<=120 for n in names):raise ValueError("Invalid collection scope")
    if not names:return {}
    result=dict.fromkeys(names,0)
    with db.transaction() as s:
        for name,count in s.execute(select(VectorRecord.collection,func.count()).where(VectorRecord.collection.in_(names)).group_by(VectorRecord.collection)):
            result[name]=count
    return result
