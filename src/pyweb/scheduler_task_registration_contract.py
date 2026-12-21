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


def registry_capacity(registry):
    if not isinstance(registry,TaskRegistry): raise TypeError('Expected registry')
    return registry.max_tasks-len(registry.tasks)


def registry_contains(registry,names):
    rows=tuple(islice(names,1001))
    if len(rows)>1000 or any(not isinstance(n,str) for n in rows): raise ValueError('Invalid names')
    return {n:registry.has_task(n) for n in rows}


def registry_diff(previous,current):
    before=previous.inventory();after=current.inventory()
    return {'added':tuple(sorted(after.keys()-before.keys())),'removed':tuple(sorted(before.keys()-after.keys())),'changed':tuple(sorted(n for n in before.keys()&after.keys() if before[n]!=after[n]))}


def registry_due_rate(registry):
    from fractions import Fraction
    return sum((Fraction(1,seconds) for seconds in registry.inventory().values()),Fraction())


def registry_interval_bounds(registry):
    rows=tuple(registry.inventory().values())
    return (min(rows),max(rows)) if rows else None


def registry_prefix(registry,prefix):
    if not isinstance(prefix,str): raise ValueError('Expected prefix')
    return tuple(n for n in registry.task_names() if n.startswith(prefix))


def registry_validate_plan(registry,entries):
    rows=registry.validate_batch(entries)
    if len(rows)>registry_capacity(registry) or any(len(n)>200 or not n.strip() or s>2**31-1 for n,s,_ in rows): raise ValueError('Invalid task plan')
    return rows


def registry_register_plan(registry,entries):
    rows=registry_validate_plan(registry,entries)
    return registry.register_batch(rows)


def registry_require_capacity(registry,count):
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    if count>registry_capacity(registry): raise RuntimeError('Task capacity exceeded')
    return registry


def registry_json_report(registry):
    import json
    return json.dumps({**registry.registration_report(),'remaining_capacity':registry_capacity(registry)},sort_keys=True)

def registry_task_count(registry):
    return len(registry.inventory())

def registry_is_full(registry):
    return registry_capacity(registry)==0

def registry_has_all(registry,names):
    return all(registry_contains(registry,names).values())

def registry_has_any(registry,names):
    return any(registry_contains(registry,names).values())

def registry_select(registry,names):
    selected=registry_contains(registry,names);inventory=registry.inventory()
    return {k:inventory[k] for k,v in selected.items() if v}

def registry_interval_counts(registry):
    return {k:len(v) for k,v in registry.interval_groups().items()}

def registry_missing_plan(registry,expected):
    if not isinstance(expected,dict) or len(expected)>1000 or any(not isinstance(k,str) or not k or type(v) is not int or not 1<=v<=2**31-1 for k,v in expected.items()): raise ValueError('Invalid expected inventory')
    return {k:v for k,v in expected.items() if not registry.has_task(k)}

def registry_require_intervals(registry,expected):
    registry_missing_plan(registry,expected)
    if registry.interval_mismatches(expected): raise RuntimeError('Schedule inventory mismatch')
    return registry

def registry_plan_report(registry,entries):
    rows=registry_validate_plan(registry,entries)
    return {'names':tuple(n for n,_,_ in rows),'intervals':{n:s for n,s,_ in rows},'remaining_capacity':registry_capacity(registry)-len(rows)}

def registry_register_missing(registry,expected,callbacks):
    missing=registry_missing_plan(registry,expected)
    if not isinstance(callbacks,dict) or not missing.keys()<=callbacks.keys() or any(not callable(callbacks[k]) for k in missing): raise ValueError('Invalid callbacks')
    existing={k:v for k,v in expected.items() if k not in missing}
    registry_require_intervals(registry,existing)
    return registry_register_plan(registry,[(k,v,callbacks[k]) for k,v in missing.items()]) if missing else ()
