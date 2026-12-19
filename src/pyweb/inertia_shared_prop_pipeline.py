from .inertia import key
from itertools import islice
import inspect
class SharedProps:
    def __init__(self,providers=(),*,max_providers=32,max_props=256):
        if type(max_providers) is not int or not 1<=max_providers<=256 or type(max_props) is not int or not 1<=max_props<=4096: raise ValueError("Invalid shared prop budget")
        self.providers=tuple(islice(providers,max_providers+1))
        if len(self.providers)>max_providers: raise ValueError("Provider budget exceeded")
        if not all(callable(p) and not inspect.iscoroutinefunction(p) for p in self.providers): raise TypeError("Synchronous provider callbacks required")
        self.max_props=max_props
    def __call__(self,request):
        result={}
        for provider in self.providers:
            values=provider(request)
            if inspect.iscoroutine(values):
                values.close()
                raise TypeError("Synchronous provider callbacks required")
            if not isinstance(values,dict) or any(not key(k) for k in values): raise ValueError("Invalid shared props")
            if result.keys() & values.keys(): raise ValueError("Duplicate shared prop")
            if len(result)+len(values)>self.max_props: raise ValueError("Shared prop budget exceeded")
            result.update(values)
        return result
