from threading import Lock

_MAX_GENERATION=2**63-1

def _generation_value(value):
    if type(value) is not int or not 0<=value<=_MAX_GENERATION:raise ValueError("Invalid generation")
    return value

def _next_generation(value,steps=1):
    if value>_MAX_GENERATION-steps:raise OverflowError("Generation exhausted")
    return value+steps
class GenerationTracker:
    def __init__(self):
        self._values={}
        self._lock=Lock()
    @staticmethod
    def _validate(namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>256 or any(ord(c)<32 or ord(c)==127 for c in namespace):
            raise ValueError("Invalid namespace")
    def current(self,namespace):
        self._validate(namespace)
        with self._lock: return self._values.get(namespace,0)
    def advance(self,namespace):
        self._validate(namespace)
        with self._lock:
            value=_next_generation(self._values.get(namespace,0))
            self._values[namespace]=value
            return value
    def matches(self,namespace,generation):
        _generation_value(generation)
        return self.current(namespace)==generation

    def advance_if_current(self,namespace,expected):
        self._validate(namespace)
        _generation_value(expected)
        with self._lock:
            current=self._values.get(namespace,0)
            if current!=expected:return None
            value=_next_generation(current)
            self._values[namespace]=value
            return value

    def current_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500: raise ValueError('Invalid namespace selection')
        for n in names: self._validate(n)
        with self._lock: return {n:self._values.get(n,0) for n in names}

    def advance_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500: raise ValueError('Invalid namespace selection')
        for n in names: self._validate(n)
        if len(set(names))!=len(names): raise ValueError('Duplicate namespace')
        with self._lock:
            result={n:_next_generation(self._values.get(n,0)) for n in names};self._values.update(result);return result

    def matches_many(self,expected):
        if not isinstance(expected,dict) or len(expected)>500 or any(type(v) is not int or not 0<=v<=_MAX_GENERATION for v in expected.values()): raise ValueError('Invalid generations')
        return self.current_many(list(expected))==expected

    def advance_if_all_current(self,expected):
        if not isinstance(expected,dict) or not 1<=len(expected)<=500 or any(type(v) is not int or not 0<=v<=_MAX_GENERATION for v in expected.values()): raise ValueError('Invalid generations')
        for n in expected: self._validate(n)
        with self._lock:
            if any(self._values.get(n,0)!=v for n,v in expected.items()): return None
            result={n:_next_generation(v) for n,v in expected.items()};self._values.update(result);return result

    def changed(self,expected):
        if not isinstance(expected,dict) or len(expected)>500 or any(type(v) is not int or not 0<=v<=_MAX_GENERATION for v in expected.values()): raise ValueError('Invalid generations')
        current=self.current_many(list(expected))
        return tuple(n for n in expected if expected[n]!=current[n])

    def snapshot(self):
        with self._lock: return dict(self._values)

    def namespaces(self):
        with self._lock: return tuple(sorted(self._values))

    def count(self):
        with self._lock: return len(self._values)

    def advance_to(self,namespace,generation):
        self._validate(namespace)
        if type(generation) is not int or generation<0: raise ValueError('Invalid generation')
        with self._lock:
            current=max(self._values.get(namespace,0),generation)
            if current: self._values[namespace]=current
            return current

    def advance_all(self):
        with self._lock:
            self._values={n:_next_generation(v) for n,v in self._values.items()};return dict(self._values)

    def checkpoint(self):
        with self._lock: return {"generations":dict(self._values)}

    def merge_checkpoint(self,document):
        rows=self._checkpoint_values(document)
        with self._lock:
            changed={}
            for key,value in rows.items():
                if value>self._values.get(key,0):
                    self._values[key]=value;changed[key]=value
            return changed

    @classmethod
    def from_checkpoint(cls,document):
        tracker=cls();tracker.merge_checkpoint(document);return tracker

    def clone(self):
        return self.from_checkpoint(self.checkpoint())

    @classmethod
    def _checkpoint_values(cls,document):
        if not isinstance(document,dict) or set(document)!={"generations"} or not isinstance(document["generations"],dict) or len(document["generations"])>10000:
            raise ValueError("Invalid checkpoint")
        rows=dict(document["generations"])
        for key,value in rows.items():
            cls._validate(key)
            _generation_value(value)
        return rows

    def advance_by(self,namespace,steps):
        self._validate(namespace)
        if type(steps) is not int or not 1<=steps<=10000: raise ValueError("Invalid steps")
        with self._lock:
            value=_next_generation(self._values.get(namespace,0),steps)
            self._values[namespace]=value
            return value

    def advance_to_many(self,values):
        return self.merge_checkpoint({"generations":values})

    def behind(self,document):
        rows=self._checkpoint_values(document)
        with self._lock: return tuple(k for k,v in rows.items() if self._values.get(k,0)<v)

    def ahead(self,document):
        rows=self._checkpoint_values(document)
        with self._lock: return tuple(k for k,v in self._values.items() if v>rows.get(k,0))

    def current_at_least(self,namespace,minimum):
        _generation_value(minimum)
        return self.current(namespace)>=minimum

    def advance_selected(self,names,expected):
        if not isinstance(names,(list,tuple)) or not names or len(names)>500 or len(set(names))!=len(names): raise ValueError("Invalid selection")
        rows=self._checkpoint_values({"generations":expected})
        if set(names)!=set(rows): raise ValueError("Missing expected generations")
        return self.advance_if_all_current(rows)

def generation_document(values):
    return {'generations':GenerationTracker._checkpoint_values({'generations':values})}

def generation_checkpoint_delta(before,after):
    a,b=map(GenerationTracker._checkpoint_values,(before,after))
    return {k:b.get(k,0)-a.get(k,0) for k in sorted(a.keys()|b.keys()) if a.get(k,0)!=b.get(k,0)}

def generation_require_monotonic(before,after):
    if any(v<0 for v in generation_checkpoint_delta(before,after).values()): raise ValueError('Generation moved backward')
    return generation_document(GenerationTracker._checkpoint_values(after))

def generation_checkpoint_digest(document):
    import hashlib,json
    rows=GenerationTracker._checkpoint_values(document)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def generation_merge_documents(*documents):
    if not 1<=len(documents)<=32: raise ValueError('Invalid checkpoint inventory')
    result={}
    for doc in documents:
        for k,v in GenerationTracker._checkpoint_values(doc).items(): result[k]=max(result.get(k,0),v)
    return generation_document(result)

def generation_select_document(document,names):
    rows=GenerationTracker._checkpoint_values(document)
    if not isinstance(names,(tuple,list)) or len(names)>500 or len(set(names))!=len(names): raise ValueError('Invalid selection')
    for name in names: GenerationTracker._validate(name)
    return generation_document({k:rows.get(k,0) for k in names})

def generation_checkpoint_report(local,remote):
    a,b=map(GenerationTracker._checkpoint_values,(local,remote));delta=generation_checkpoint_delta(local,remote)
    return {'behind':tuple(k for k,v in delta.items() if v>0),'ahead':tuple(k for k,v in delta.items() if v<0),'equal':tuple(sorted(k for k in a.keys()|b.keys() if a.get(k,0)==b.get(k,0)))}

def generation_compare_and_advance(tracker,document):
    rows=GenerationTracker._checkpoint_values(document)
    return tracker.advance_if_all_current(rows)

def generation_require_current(tracker,document):
    rows=GenerationTracker._checkpoint_values(document)
    if not tracker.matches_many(rows): raise RuntimeError('Stale cache generation')
    return generation_document(rows)

def generation_guarded_read(tracker,names,reader):
    from .orm_tools import sync_call
    if not callable(reader): raise TypeError('Expected reader')
    before=tracker.current_many(names);value=sync_call(reader);generation_require_current(tracker,generation_document(before))
    return value


from sqlalchemy import String,BigInteger,select,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model

class CacheGenerationRow(Model):
    __tablename__="pyweb_cache_generations"
    namespace:Mapped[str]=mapped_column(String(256),primary_key=True)
    generation:Mapped[int]=mapped_column(BigInteger)

class SQLGenerationTracker:
    """Shared generation counters. Create the mapped table through a migration first."""
    def __init__(self,db):self.db=db

    def ensure(self,session,namespace):
        GenerationTracker._validate(namespace)
        if not session.in_transaction():raise RuntimeError("Transaction required")
        if session.get(CacheGenerationRow,namespace) is None:
            try:
                with session.begin_nested():
                    session.add(CacheGenerationRow(namespace=namespace,generation=0));session.flush()
            except IntegrityError:
                if session.get(CacheGenerationRow,namespace) is None:raise

    def current(self,namespace):
        GenerationTracker._validate(namespace)
        with self.db.transaction() as s:
            value=s.scalar(select(CacheGenerationRow.generation).where(CacheGenerationRow.namespace==namespace))
            return 0 if value is None else value

    def current_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500:raise ValueError("Invalid namespace inventory")
        for name in names:GenerationTracker._validate(name)
        with self.db.transaction() as s:
            rows=dict(s.execute(select(CacheGenerationRow.namespace,CacheGenerationRow.generation).where(CacheGenerationRow.namespace.in_(names))).all())
        return {k:rows.get(k,0) for k in names}

    def advance(self,namespace):
        with self.db.transaction() as s:
            self.ensure(s,namespace)
            value=s.execute(update(CacheGenerationRow).where(CacheGenerationRow.namespace==namespace,CacheGenerationRow.generation<2**63-1).values(generation=CacheGenerationRow.generation+1).returning(CacheGenerationRow.generation)).scalar_one_or_none()
            if value is None:raise OverflowError("Generation exhausted")
            return value

    def advance_if_current(self,namespace,expected):
        if type(expected) is not int or not 0<=expected<2**63-1:raise ValueError("Invalid generation")
        with self.db.transaction() as s:
            self.ensure(s,namespace)
            return s.execute(update(CacheGenerationRow).where(CacheGenerationRow.namespace==namespace,CacheGenerationRow.generation==expected).values(generation=expected+1).returning(CacheGenerationRow.generation)).scalar_one_or_none()

    def matches_many(self,expected):
        rows=GenerationTracker._checkpoint_values({"generations":expected})
        if len(rows)>500:raise ValueError("Generation budget exceeded")
        return self.current_many(list(rows))==rows

    def advance_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500:raise ValueError("Invalid namespace inventory")
        for name in names:GenerationTracker._validate(name)
        if len(set(names))!=len(names):raise ValueError("Duplicate namespace")
        result={}
        with self.db.transaction() as s:
            for namespace in sorted(names):
                self.ensure(s,namespace)
                value=s.execute(update(CacheGenerationRow).where(CacheGenerationRow.namespace==namespace,CacheGenerationRow.generation<_MAX_GENERATION).values(generation=CacheGenerationRow.generation+1).returning(CacheGenerationRow.generation)).scalar_one_or_none()
                if value is None:raise OverflowError("Generation exhausted")
                result[namespace]=value
        return {k:result[k] for k in names}

    def advance_if_all_current(self,expected):
        if not isinstance(expected,dict) or not 1<=len(expected)<=500 or any(type(v) is not int or not 0<=v<2**63-1 for v in expected.values()):raise ValueError("Invalid generations")
        for k in expected:GenerationTracker._validate(k)
        class Conflict(Exception):pass
        try:
            with self.db.transaction() as s:
                for k in sorted(expected):
                    self.ensure(s,k)
                    if s.execute(update(CacheGenerationRow).where(CacheGenerationRow.namespace==k,CacheGenerationRow.generation==expected[k]).values(generation=expected[k]+1)).rowcount!=1:raise Conflict()
        except Conflict:return None
        return {k:v+1 for k,v in expected.items()}

    def matches(self,namespace,generation):
        _generation_value(generation)
        return self.current(namespace)==generation

    def changed(self,expected):
        if not isinstance(expected,dict) or any(type(v) is not int or not 0<=v<=_MAX_GENERATION for v in expected.values()):raise ValueError("Invalid generations")
        rows=self.current_many(list(expected))
        return tuple(k for k,v in expected.items() if rows[k]!=v)

    def versioned_key(self,namespace,key):
        import hashlib,json
        if not isinstance(key,str) or not key or len(key)>1024:raise ValueError("Invalid cache key")
        return "generation:"+hashlib.sha256(json.dumps([namespace,self.current(namespace),key],separators=(",",":")).encode()).hexdigest()

    def authorized_advance(self,namespace,*,actor,authorize):
        from .orm_tools import sync_call
        GenerationTracker._validate(namespace)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,namespace) is not True:raise PermissionError("Generation advance denied")
        return self.advance(namespace)


def generation_dependency_plan(tracker,names):
    rows=tracker.current_many(names)
    if not rows:raise ValueError("Empty dependency plan")
    return rows

def generation_require_dependency_current(tracker,plan):
    checked=GenerationTracker._checkpoint_values({"generations":plan})
    if not 1<=len(checked)<=500:raise ValueError("Invalid dependency plan")
    if not tracker.matches_many(checked):raise RuntimeError("Stale generation")
    return checked

def generation_dependency_key(tracker,names,key):
    import hashlib,json
    if not isinstance(key,str) or not 1<=len(key)<=1024 or any(ord(c)<32 or ord(c)==127 for c in key):raise ValueError("Invalid key")
    plan=generation_dependency_plan(tracker,names)
    return hashlib.sha256(json.dumps([sorted(plan.items()),key],separators=(",",":")).encode()).hexdigest()

def generation_dependency_read(tracker,plan,load):
    from .orm_tools import sync_call
    checked=generation_require_dependency_current(tracker,plan)
    value=sync_call(load)
    generation_require_dependency_current(tracker,checked)
    return value

def generation_dependency_advance(tracker,plan):
    result=tracker.advance_if_all_current(plan)
    if result is None:raise RuntimeError("Stale generation")
    return result

def generation_dependency_diff(tracker,plan):
    plan=GenerationTracker._checkpoint_values({"generations":plan})
    if len(plan)>500:raise ValueError("Dependency budget exceeded")
    current=tracker.current_many(list(plan))
    return {k:(plan[k],current[k]) for k in plan if plan[k]!=current[k]}

def generation_dependency_merge(plans):
    from itertools import islice
    result={}
    rows=tuple(islice(plans,101))
    if len(rows)>100:raise ValueError("Plan budget exceeded")
    for plan in rows:
        checked=GenerationTracker._checkpoint_values({"generations":plan})
        for k,v in checked.items():
            if k in result and result[k]!=v:raise ValueError("Conflicting generation")
            result[k]=v
    if len(result)>500:raise ValueError("Dependency budget exceeded")
    return result

def generation_dependency_select(plan,names):
    rows=GenerationTracker._checkpoint_values({"generations":plan})
    if not isinstance(names,(list,tuple)) or not set(names)<=rows.keys():raise ValueError("Unknown dependency")
    return {k:rows[k] for k in names}

def generation_dependency_publish(tracker,plan,value,publish):
    from .orm_tools import sync_call
    checked=generation_require_dependency_current(tracker,plan)
    result=sync_call(publish,dict(checked),value)
    generation_require_dependency_current(tracker,checked)
    return result

def generation_dependency_report(tracker,plans):
    if not isinstance(plans,dict) or len(plans)>100:raise ValueError("Invalid plans")
    result={}
    for key,plan in plans.items():
        changes=generation_dependency_diff(tracker,plan)
        result[key]={"current":not changes,"changed":tuple(changes)}
    return result
