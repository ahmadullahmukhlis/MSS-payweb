class FailingStorage:
    def __init__(self,storage,*,operations):
        self.storage=storage
        self.operations=set(operations)
        if not self.operations<=set(("put","get","delete","put_stream","open_read")):raise ValueError("Unsupported operation")
    def __getattr__(self,name):
        method=getattr(self.storage,name)
        if name not in self.operations:return method
        def fail(*args,**kwargs):raise OSError("Injected storage failure: "+name)
        return fail
