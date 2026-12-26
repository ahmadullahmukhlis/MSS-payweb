from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock
from .database_transaction_readonly import readonly_rows,readonly_scalar,readonly_transaction
from .orm_tools import sync_call


class ReplicaRouter:
    def __init__(self,primary,replicas):
        if primary.engine.dialect.name!='postgresql' or not isinstance(replicas,dict) or len(replicas)>32 or any(not isinstance(k,str) or not k.isidentifier() or k=='primary' or v.engine.dialect.name!='postgresql' for k,v in replicas.items()):raise ValueError('PostgreSQL connection policy required')
        self.primary=primary;self.replicas=dict(replicas);self._state=ContextVar('replica_route',default=None);self._cursor=0;self._lock=Lock();self._unhealthy=set()

    def scope(self):
        @contextmanager
        def manager():
            if self._state.get() is not None:raise RuntimeError('Replica scope already active')
            token=self._state.set(False)
            try:yield self
            finally:self._state.reset(token)
        return manager()

    def pin_primary(self):
        if self._state.get() is None:raise RuntimeError('Replica scope required')
        self._state.set(True)

    def choose(self,*,consistent=False):
        if type(consistent) is not bool:raise ValueError('Invalid consistency policy')
        if consistent or self._state.get() is not False:return 'primary',self.primary
        with self._lock:
            names=tuple(k for k in self.replicas if k not in self._unhealthy)
            if not names:return 'primary',self.primary
            name=names[self._cursor%len(names)];self._cursor+=1
        return name,self.replicas[name]

    def set_replica_health(self,name,healthy):
        if name not in self.replicas or type(healthy) is not bool:raise ValueError('Invalid replica health')
        with self._lock:
            if healthy:self._unhealthy.discard(name)
            else:self._unhealthy.add(name)

    def health(self):
        with self._lock:return {k:k not in self._unhealthy for k in self.replicas}

    def write(self,callback):
        if self._state.get() is None:raise RuntimeError('Replica scope required')
        if not callable(callback):raise TypeError('Expected write callback')
        self.pin_primary()
        with self.primary.transaction() as session:value=sync_call(callback,session)
        return value

    def read_rows(self,statement,parameters=None,*,limit=1000,consistent=False):
        name,db=self.choose(consistent=consistent)
        return readonly_rows(db,statement,parameters,limit=limit)

    def read_scalar(self,statement,parameters=None,*,consistent=False):
        return readonly_scalar(self.choose(consistent=consistent)[1],statement,parameters)

    def read_transaction(self,*,consistent=False):
        return readonly_transaction(self.choose(consistent=consistent)[1])
