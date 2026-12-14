import hashlib
from sqlalchemy import delete,select
from .agents import VectorRecord
def remove_if_unchanged(db,collection,key,expected_sha256,*,actor,authorize):
    if authorize(actor,collection,key,"delete") is not True:raise PermissionError("Record unavailable")
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    with db.transaction() as s:
        row=s.execute(select(VectorRecord.text,VectorRecord.vector).where(VectorRecord.collection==collection,VectorRecord.key==key)).one_or_none()
        if row is None or hashlib.sha256(row.text.encode()).hexdigest()!=expected_sha256:return False
        return s.execute(delete(VectorRecord).where(VectorRecord.collection==collection,VectorRecord.key==key,VectorRecord.text==row.text,VectorRecord.vector==row.vector)).rowcount==1
