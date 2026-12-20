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

    def task_names(self):
        return tuple(sorted(self.tasks))

    def has_task(self,name):
        return isinstance(name,str) and name in self.tasks

    def interval(self,name):
        return self.tasks[name]

    def missing_tasks(self,names):
        return tuple(sorted(set(names)-self.tasks.keys()))

    def tasks_with_interval(self,minimum,maximum):
        if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum:raise ValueError("Invalid interval bounds")
        return tuple(sorted(n for n,s in self.tasks.items() if minimum<=s<=maximum))

    def interval_groups(self):
        result={}
        for name in self.task_names():result.setdefault(self.tasks[name],[]).append(name)
        return {s:tuple(names) for s,names in sorted(result.items())}

    def validate_batch(self,entries):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100:raise ValueError("Invalid task batch")
        names=set(self.tasks);prepared=[]
        for entry in entries:
            if not isinstance(entry,(list,tuple)) or len(entry)!=3:raise ValueError("Invalid task")
            name,seconds,callback=entry
            if not isinstance(name,str) or not name or name in names or type(seconds) is not int or seconds<1 or not callable(callback):raise ValueError("Invalid or duplicate task")
            names.add(name);prepared.append((name,seconds,callback))
        return tuple(prepared)

    def register_batch(self,entries):
        prepared=self.validate_batch(entries)
        for name,seconds,callback in prepared:self.every(name,seconds,callback)
        return tuple(name for name,_,_ in prepared)

    def interval_mismatches(self,expected):
        if not isinstance(expected,dict) or any(type(s) is not int or s<1 for s in expected.values()):raise ValueError("Invalid expected intervals")
        return {n:{"expected":s,"actual":self.tasks.get(n)} for n,s in expected.items() if self.tasks.get(n)!=s}

    def registration_report(self):
        return {"count":len(self.tasks),"tasks":self.inventory(),"groups":self.interval_groups()}

