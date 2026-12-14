import hashlib
from sqlalchemy import delete
from .agents import VectorRecord
def remove_document(index,document_id,*,actor,authorize):
    if not isinstance(document_id,str) or not document_id or len(document_id)>128:raise ValueError("Invalid document")
    if authorize(actor,index.collection,document_id) is not True:raise PermissionError("Document unavailable")
    prefix=hashlib.sha256(document_id.encode()).hexdigest()+":"
    with index.db.transaction() as s:
        result=s.execute(delete(VectorRecord).where(VectorRecord.collection==index.collection,VectorRecord.key.startswith(prefix)))
        return result.rowcount
