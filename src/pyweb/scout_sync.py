"""Queue-backed reconciliation of one explicitly scoped search index."""
from sqlalchemy import inspect,select
from .database import Model
from .scout import MeiliEngine
from .scout_collection_engine import CollectionEngine
from .scout_import import wait_task

class SearchSync:
    def __init__(self,queue,engine,model,*,job,scope,project,lock,wait=wait_task):
        if not isinstance(engine,(MeiliEngine,CollectionEngine)) or not isinstance(model,type) or not issubclass(model,Model) or not all(callable(v) for v in (scope,project,lock,wait)):
            raise TypeError("Explicit index scope, projection and lock required")
        mapper=inspect(model)
        if len(mapper.primary_key)!=1 or mapper.primary_key[0].type.python_type is not int:raise ValueError("Integer primary key required")
        if not isinstance(job,str) or not job or len(job)>200 or job in queue.handlers:raise ValueError("Unique queue job required")
        self.queue,self.engine,self.model,self.job=queue,engine,model,job
        self.scope,self.project,self.lock,self.wait=scope,project,lock,wait
        self.pk=getattr(model,mapper.get_property_by_column(mapper.primary_key[0]).key)
        queue.register(job,self.handle)
    @staticmethod
    def _identity(value):
        if type(value) is not int or not 1<=value<2**63:raise ValueError("Invalid record identity")
        return value
    def enqueue(self,session,identity):
        if not session.in_transaction() or session.get_bind() is not self.queue.db.engine:raise ValueError("Use the business database transaction")
        return self.queue.dispatch(self.job,{"id":self._identity(identity)},session=session)
    def handle(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"id"}:raise ValueError("Invalid search job")
        identity=self._identity(payload["id"])
        # Serialize provider mutations for this index/identity until its task settles.
        with self.lock(self.engine.index,str(identity)):
            predicate=self.scope()
            if predicate is None:raise PermissionError("Index scope required")
            stmt=select(self.model).where(predicate,self.pk==identity)
            if hasattr(self.model,"deleted_at"):stmt=stmt.where(self.model.deleted_at.is_(None))
            with self.queue.db.transaction() as s:
                row=s.scalar(stmt)
                document=None if row is None else self.project(row)
                if row is not None and (not isinstance(document,dict) or document.get("id")!=str(identity)):
                    raise ValueError("Projection identity mismatch")
            task=self.engine.delete(str(identity)) if document is None else self.engine.index_documents([document])
            self.wait(self.engine,task)
