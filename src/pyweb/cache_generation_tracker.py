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
