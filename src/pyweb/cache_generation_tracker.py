from threading import Lock
class GenerationTracker:
    def __init__(self):
        self._values={}
        self._lock=Lock()
    @staticmethod
    def _validate(namespace):
        if not isinstance(namespace,str) or not namespace or len(namespace)>256:
            raise ValueError("Invalid namespace")
    def current(self,namespace):
        self._validate(namespace)
        with self._lock: return self._values.get(namespace,0)
    def advance(self,namespace):
        self._validate(namespace)
        with self._lock:
            value=self._values.get(namespace,0)+1
            self._values[namespace]=value
            return value
    def matches(self,namespace,generation):
        if type(generation) is not int or generation<0: raise ValueError("Invalid generation")
        return self.current(namespace)==generation

    def advance_if_current(self,namespace,expected):
        self._validate(namespace)
        if type(expected) is not int or expected<0:raise ValueError("Invalid generation")
        with self._lock:
            current=self._values.get(namespace,0)
            if current!=expected:return None
            self._values[namespace]=current+1
            return current+1

    def current_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500: raise ValueError('Invalid namespace selection')
        for n in names: self._validate(n)
        with self._lock: return {n:self._values.get(n,0) for n in names}

    def advance_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>500: raise ValueError('Invalid namespace selection')
        for n in names: self._validate(n)
        if len(set(names))!=len(names): raise ValueError('Duplicate namespace')
        with self._lock:
            result={n:self._values.get(n,0)+1 for n in names};self._values.update(result);return result

    def matches_many(self,expected):
        if not isinstance(expected,dict) or len(expected)>500 or any(type(v) is not int or v<0 for v in expected.values()): raise ValueError('Invalid generations')
        return self.current_many(list(expected))==expected

    def advance_if_all_current(self,expected):
        if not isinstance(expected,dict) or not 1<=len(expected)<=500 or any(type(v) is not int or v<0 for v in expected.values()): raise ValueError('Invalid generations')
        for n in expected: self._validate(n)
        with self._lock:
            if any(self._values.get(n,0)!=v for n,v in expected.items()): return None
            result={n:v+1 for n,v in expected.items()};self._values.update(result);return result

    def changed(self,expected):
        if not isinstance(expected,dict) or len(expected)>500 or any(type(v) is not int or v<0 for v in expected.values()): raise ValueError('Invalid generations')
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
            self._values={n:v+1 for n,v in self._values.items()};return dict(self._values)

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
            if type(value) is not int or value<0: raise ValueError("Invalid generation")
        return rows

    def advance_by(self,namespace,steps):
        self._validate(namespace)
        if type(steps) is not int or not 1<=steps<=10000: raise ValueError("Invalid steps")
        with self._lock:
            value=self._values.get(namespace,0)+steps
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
        if type(minimum) is not int or minimum<0: raise ValueError("Invalid generation")
        return self.current(namespace)>=minimum

    def advance_selected(self,names,expected):
        if not isinstance(names,(list,tuple)) or not names or len(names)>500 or len(set(names))!=len(names): raise ValueError("Invalid selection")
        rows=self._checkpoint_values({"generations":expected})
        if set(names)!=set(rows): raise ValueError("Missing expected generations")
        return self.advance_if_all_current(rows)

def generation_dependency_plan(tracker,names):
    rows=tracker.current_many(names)
    if not rows:raise ValueError("Empty dependency plan")
    return rows

def generation_require_current(tracker,plan):
    if not tracker.matches_many(plan):raise RuntimeError("Stale generation")
    return dict(plan)

def generation_dependency_key(tracker,names,key):
    import hashlib,json
    if not isinstance(key,str) or not key:raise ValueError("Invalid key")
    plan=generation_dependency_plan(tracker,names)
    return hashlib.sha256(json.dumps([sorted(plan.items()),key],separators=(",",":")).encode()).hexdigest()

def generation_dependency_read(tracker,plan,load):
    from .orm_tools import sync_call
    generation_require_current(tracker,plan)
    value=sync_call(load)
    generation_require_current(tracker,plan)
    return value

def generation_dependency_advance(tracker,plan):
    result=tracker.advance_if_all_current(plan)
    if result is None:raise RuntimeError("Stale generation")
    return result

def generation_dependency_diff(tracker,plan):
    tracker.matches_many(plan)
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
    generation_require_current(tracker,plan)
    result=sync_call(publish,dict(plan),value)
    generation_require_current(tracker,plan)
    return result

def generation_dependency_report(tracker,plans):
    if not isinstance(plans,dict) or len(plans)>100:raise ValueError("Invalid plans")
    return {k:{"current":tracker.matches_many(v),"changed":tracker.changed(v)} for k,v in plans.items()}
