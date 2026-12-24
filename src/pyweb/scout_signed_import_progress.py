"""Signed, scope-bound Scout import checkpoints for trusted application services.

The caller derives scope from the authenticated principal and the current
authorization/filter policy. Signing protects checkpoint integrity; it does
not confer permission or prevent replay of an older valid checkpoint.
"""
from hashlib import sha256
import json

from .security import Signer
from .scout_import import ModelImport,wait_task
from .scout_import_run import (
    import_progress_validate,run_import_progress,ImportInterrupted,
)
from .orm_tools import sync_call


class SignedImportProgress:
    def __init__(self,key,*,ttl=3600):
        self.signer=Signer(key)
        if type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid checkpoint lifetime")
        self.ttl=ttl

    @staticmethod
    def binding(importer,scope):
        if not isinstance(importer,ModelImport):
            raise TypeError("Expected ModelImport")
        if (not isinstance(scope,str) or not scope or len(scope)>512
                or any(ord(c)<32 or ord(c)==127 for c in scope)):
            raise ValueError("Invalid import scope")
        try:
            raw=scope.encode("utf-8")
        except UnicodeError:
            raise ValueError("Invalid import scope") from None
        if len(raw)>1024:
            raise ValueError("Invalid import scope")
        model=importer.model
        from sqlalchemy import inspect
        mapper=inspect(model)
        return sha256(json.dumps([importer.engine.index,model.__module__,
            model.__qualname__,mapper.local_table.fullname,scope],
            ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

    def issue(self,importer,scope,progress):
        row=import_progress_validate(progress)
        return self.signer.sign_for("scout-import-progress-v1",
            {"binding":self.binding(importer,scope),"progress":row},ttl=self.ttl)

    def verify(self,importer,scope,token):
        binding=self.binding(importer,scope)
        if not isinstance(token,str) or not 1<=len(token)<=65536:
            raise ValueError("Invalid checkpoint token")
        row=self.signer.verify_for("scout-import-progress-v1",token)
        if not isinstance(row,dict) or set(row)!={"binding","progress"} or row["binding"]!=binding:
            raise ValueError("Checkpoint scope mismatch")
        return import_progress_validate(row["progress"])

    def run(self,importer,principal,*,scope,authorize,token=None,after=0,
            limit=100,max_batches=10,wait=wait_task,persist=None):
        """Reauthorize each run and save only explicitly acknowledged batches.

        Persist receives a signed token and must return literal True. The
        provider and persistence store are separate; a persistence failure
        may require re-indexing an already acknowledged provider batch.
        """
        binding=self.binding(importer,scope)
        if (not callable(authorize) or not callable(wait)
                or persist is not None and not callable(persist)):
            raise TypeError("Invalid import callbacks")
        if principal is None or sync_call(authorize,principal,scope) is not True:
            raise PermissionError("Import denied")
        if token is not None and after!=0:
            raise ValueError("Conflicting resume options")
        progress=None if token is None else self.verify(importer,scope,token)
        if progress is not None and progress["finished"]:
            raise ValueError("Import already finished")

        def acknowledged(engine,task):
            if sync_call(wait,engine,task) is not True:
                raise RuntimeError("Import acknowledgement missing")
            return True

        def save(row):
            if self.binding(importer,scope)!=binding:
                raise RuntimeError("Import configuration changed")
            signed=self.issue(importer,scope,row)
            return True if persist is None else sync_call(persist,signed) is True

        try:
            result=run_import_progress(importer,principal,progress=progress,after=after,
                limit=limit,max_batches=max_batches,wait=acknowledged,persist=save)
        except ImportInterrupted as exc:
            # Preserve the last confirmed and persisted checkpoint, not the
            # cursor of the potentially failed batch.
            exc.token=self.issue(importer,scope,exc.progress)
            raise
        return {"progress":result,"token":self.issue(importer,scope,result)}
