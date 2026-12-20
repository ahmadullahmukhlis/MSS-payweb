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
