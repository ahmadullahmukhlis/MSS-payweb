from itertools import islice
class TaskRegistry:
    def __init__(self,scheduler,*,max_tasks=1000):
        if type(max_tasks) is not int or not 1<=max_tasks<=10000:raise ValueError("Invalid task capacity")
        self.scheduler=scheduler
        self.tasks={}
        self.max_tasks=max_tasks
    def every(self,name,seconds,callback):
        if not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip() or name in self.tasks or len(self.tasks)>=self.max_tasks or type(seconds) is not int or not 1<=seconds<=2**31-1 or not callable(callback):raise ValueError("Invalid or duplicate task")
        self.scheduler.every(seconds,callback)
        self.tasks[name]=seconds
    def missing(self,*names):
        if len(names)>1000 or any(not isinstance(n,str) or not n for n in names):raise ValueError("Invalid task selection")
        return sorted(set(names)-self.tasks.keys())
    def require(self,*names):
        missing=self.missing(*names)
        if missing:raise RuntimeError("Missing scheduled tasks: "+", ".join(missing))
    def inventory(self):return dict(self.tasks)
