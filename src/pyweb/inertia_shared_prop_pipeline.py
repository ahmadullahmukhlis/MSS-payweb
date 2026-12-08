from .inertia import key
class SharedProps:
    def __init__(self,providers=()):
        self.providers=tuple(providers)
        if not all(callable(p) for p in self.providers):raise TypeError("Provider callbacks required")
    def __call__(self,request):
        result={}
        for provider in self.providers:
            values=provider(request)
            if not isinstance(values,dict) or any(not key(k) for k in values):raise ValueError("Invalid shared props")
            if result.keys() & values.keys():raise ValueError("Duplicate shared prop")
            result.update(values)
        return result
