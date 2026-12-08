class TaskRegistry:
    def __init__(self,scheduler):
        self.scheduler=scheduler
        self.tasks={}
    def every(self,name,seconds,callback):
        if not isinstance(name,str) or not name or name in self.tasks or type(seconds) is not int or seconds<1 or not callable(callback):raise ValueError("Invalid or duplicate task")
        self.scheduler.every(seconds,callback)
        self.tasks[name]=seconds
    def require(self,*names):
        missing=set(names)-self.tasks.keys()
        if missing:raise RuntimeError("Missing scheduled tasks: "+", ".join(sorted(missing)))
    def inventory(self):return dict(self.tasks)
