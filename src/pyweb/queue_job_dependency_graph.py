from collections import deque
from collections.abc import Mapping

def dependency_order(graph):
    if not isinstance(graph,Mapping): raise TypeError("Expected dependency mapping")
    if len(graph)>10000:raise ValueError('Job graph exceeds budget')
    if any(not isinstance(k,str) or not k for k in graph): raise ValueError("Invalid job name")
    edges={}
    followers={k:[] for k in graph}
    for job, deps in graph.items():
        if isinstance(deps,(str,bytes)): raise ValueError("Expected dependency collection")
        from itertools import islice
        raw=tuple(islice(deps,1001))
        if len(raw)>1000 or any(not isinstance(dep,str) for dep in raw):raise ValueError('Invalid dependencies')
        dependencies=tuple(dict.fromkeys(raw))
        if any(d not in graph for d in dependencies): raise ValueError("Unknown dependency")
        edges[job]=len(dependencies)
        for d in dependencies: followers[d].append(job)
    ready=deque(k for k in graph if edges[k]==0)
    result=[]
    while ready:
        job=ready.popleft()
        result.append(job)
        for child in followers[job]:
            edges[child]-=1
            if edges[child]==0: ready.append(child)
    if len(result)!=len(graph): raise ValueError("Cyclic dependency")
    return tuple(result)


def dependency_layers(graph):
    from itertools import islice
    if not isinstance(graph,Mapping) or len(graph)>10000:raise ValueError("Invalid job graph")
    normalized={}
    for job,deps in graph.items():
        if isinstance(deps,(str,bytes)):raise ValueError("Expected dependency collection")
        rows=tuple(islice(deps,1001))
        if len(rows)>1000:raise ValueError("Dependency budget exceeded")
        normalized[job]=rows
    order=dependency_order(normalized)
    depths={}
    layers=[]
    for job in order:
        depth=max((depths[dep]+1 for dep in normalized[job]),default=0)
        depths[job]=depth
        while len(layers)<=depth:layers.append([])
        layers[depth].append(job)
    return tuple(tuple(layer) for layer in layers)

def normalized_graph(graph):
    from itertools import islice
    if not isinstance(graph,Mapping) or len(graph)>10000: raise ValueError('Invalid graph')
    result={}
    for k,v in graph.items():
        if isinstance(v,(str,bytes)): raise ValueError('Expected dependencies')
        rows=tuple(islice(v,1001))
        if len(rows)>1000 or any(not isinstance(x,str) for x in rows): raise ValueError('Invalid dependencies')
        result[k]=tuple(dict.fromkeys(rows))
    dependency_order(result)
    return result

def root_jobs(graph):
    return tuple(k for k,v in normalized_graph(graph).items() if not v)

def terminal_jobs(graph):
    g=normalized_graph(graph);parents={x for rows in g.values() for x in rows}
    return tuple(k for k in g if k not in parents)

def dependencies_of(graph,job):
    return normalized_graph(graph)[job]

def dependents_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    return tuple(k for k,v in g.items() if job in v)

def ancestors_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    seen=set();pending=list(g[job])
    while pending:
        node=pending.pop()
        if node not in seen: seen.add(node);pending.extend(g[node])
    return tuple(k for k in dependency_order(g) if k in seen)

def descendants_of(graph,job):
    g=normalized_graph(graph)
    if job not in g: raise KeyError(job)
    seen={job}
    for k in dependency_order(g):
        if any(v in seen for v in g[k]): seen.add(k)
    return tuple(k for k in dependency_order(g) if k in seen and k!=job)

def ready_jobs(graph,completed):
    g=normalized_graph(graph)
    if not isinstance(completed,(list,tuple,set,frozenset)) or not set(completed)<=g.keys(): raise ValueError('Unknown completed job')
    done=set(completed)
    if any(not set(g[k])<=done for k in done): raise ValueError('Inconsistent completion set')
    return tuple(k for k in dependency_order(g) if k not in done and set(g[k])<=done)

def blocked_jobs(graph,failed):
    g=normalized_graph(graph)
    if not isinstance(failed,(list,tuple,set,frozenset)) or not set(failed)<=g.keys(): raise ValueError('Unknown failed job')
    blocked=set(failed)
    for k in dependency_order(g):
        if any(v in blocked for v in g[k]): blocked.add(k)
    return tuple(k for k in dependency_order(g) if k in blocked and k not in failed)

def dependency_report(graph):
    g=normalized_graph(graph)
    return {'jobs':len(g),'edges':sum(map(len,g.values())),'layers':dependency_layers(g),'roots':root_jobs(g),'terminals':terminal_jobs(g)}


def execution_states(graph,*,completed=(),running=(),failed=()):
    g=normalized_graph(graph)
    if any(not isinstance(v,(list,tuple,set,frozenset)) for v in (completed,running,failed)): raise ValueError('Invalid state inventory')
    a,b,c=map(set,(completed,running,failed))
    if not (a|b|c)<=g.keys() or a&b or a&c or b&c or any(not set(g[k])<=a for k in a|b|c): raise ValueError('Inconsistent job state')
    blocked=set(blocked_jobs(g,c));ready=set(ready_jobs(g,a))-b-c
    return {k:'completed' if k in a else 'running' if k in b else 'failed' if k in c else 'blocked' if k in blocked else 'ready' if k in ready else 'waiting' for k in dependency_order(g)}


def execution_counts(graph,**state):
    from collections import Counter
    return dict(Counter(execution_states(graph,**state).values()))


def dispatch_candidates(graph,*,capacity,completed=(),running=(),failed=()):
    if type(capacity) is not int or capacity<0: raise ValueError('Invalid capacity')
    rows=execution_states(graph,completed=completed,running=running,failed=failed)
    return tuple(k for k,v in rows.items() if v=='ready')[:max(0,capacity-len(running))]


def critical_path(graph,durations):
    g=normalized_graph(graph)
    if not isinstance(durations,Mapping) or durations.keys()!=g.keys() or any(type(v) is not int or not 0<=v<=2**31-1 for v in durations.values()): raise ValueError('Invalid durations')
    ends={};paths={}
    for k in dependency_order(g):
        parent=max(g[k],key=lambda p:ends[p],default=None)
        ends[k]=durations[k]+(ends[parent] if parent is not None else 0)
        paths[k]=(*(paths[parent] if parent is not None else ()),k)
    last=max(ends,key=ends.get,default=None)
    return {'duration':ends[last],'jobs':paths[last]} if last is not None else {'duration':0,'jobs':()}


def job_depths(graph):
    g=normalized_graph(graph);result={}
    for k in dependency_order(g): result[k]=max((result[d]+1 for d in g[k]),default=0)
    return result


def job_subgraph(graph,targets):
    g=normalized_graph(graph)
    if not isinstance(targets,(list,tuple)) or len(targets)>1000 or not set(targets)<=g.keys(): raise ValueError('Invalid targets')
    keep=set(targets)
    for k in reversed(dependency_order(g)):
        if k in keep: keep.update(g[k])
    return {k:g[k] for k in dependency_order(g) if k in keep}


def job_graph_changes(before,after):
    a,b=map(normalized_graph,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and set(a[k])!=set(b[k]))}


def append_job(graph,name,dependencies=()):
    g=normalized_graph(graph)
    if name in g: raise ValueError('Duplicate job')
    return normalized_graph({**g,name:dependencies})


def remove_terminal_job(graph,name):
    g=normalized_graph(graph)
    if name not in terminal_jobs(g): raise ValueError('Not a terminal job')
    return {k:v for k,v in g.items() if k!=name}


def graph_completion_report(graph,**state):
    rows=execution_states(graph,**state);count=sum(v=='completed' for v in rows.values())
    return {'total':len(rows),'completed':count,'finished':all(v in ('completed','failed','blocked') for v in rows.values()),'successful':all(v=='completed' for v in rows.values())}

class JobGraphRun:
    """In-memory coordinator; callers own persistence and synchronization."""
    def __init__(self,graph):
        self.graph=normalized_graph(graph);self._completed=set();self._running=set();self._failed=set()

    def states(self):
        return execution_states(self.graph,completed=self._completed,running=self._running,failed=self._failed)

    def candidates(self,capacity):
        return dispatch_candidates(self.graph,capacity=capacity,completed=self._completed,running=self._running,failed=self._failed)

    def start(self,job):
        if self.states().get(job)!="ready":raise ValueError("Job not ready")
        self._running.add(job);return job

    def complete(self,job):
        if job not in self._running:raise ValueError("Job not running")
        self._running.remove(job);self._completed.add(job)

    def fail(self,job):
        if job not in self._running:raise ValueError("Job not running")
        self._running.remove(job);self._failed.add(job)

    def retry(self,job):
        if job not in self._failed:raise ValueError("Job not failed")
        self._failed.remove(job)

    def checkpoint(self):
        order=dependency_order(self.graph)
        return {"graph":{k:list(v) for k,v in self.graph.items()},"completed":[k for k in order if k in self._completed],"running":[k for k in order if k in self._running],"failed":[k for k in order if k in self._failed]}

    @classmethod
    def restore(cls,document):
        if not isinstance(document,dict) or set(document)!={"graph","completed","running","failed"}:raise ValueError("Invalid checkpoint")
        run=cls(document["graph"])
        for name in ("completed","running","failed"):
            rows=document[name]
            if not isinstance(rows,list) or any(not isinstance(v,str) for v in rows) or len(rows)!=len(set(rows)):raise ValueError("Invalid checkpoint state")
            setattr(run,"_"+name,set(rows))
        run.states()
        return run

    def report(self):
        return graph_completion_report(self.graph,completed=self._completed,running=self._running,failed=self._failed)

    def execute_ready(self,handlers,*,capacity=1):
        from .orm_tools import sync_call
        if not isinstance(handlers,dict) or handlers.keys()!=self.graph.keys() or any(not callable(v) for v in handlers.values()):raise ValueError("Invalid handler registry")
        results={}
        for job in self.candidates(capacity):
            self.start(job)
            try:results[job]=sync_call(handlers[job])
            except Exception:
                self.fail(job);raise
            else:self.complete(job)
        return results

def schedule_earliest_times(graph,durations):
    g=normalized_graph(graph);critical_path(g,durations);result={}
    for k in dependency_order(g):
        start=max((result[p]['finish'] for p in g[k]),default=0);result[k]={'start':start,'finish':start+durations[k]}
    return result

def schedule_latest_times(graph,durations,*,deadline=None):
    g=normalized_graph(graph);earliest=schedule_earliest_times(g,durations);end=max((v['finish'] for v in earliest.values()),default=0)
    if deadline is None: deadline=end
    if type(deadline) is not int or deadline<end: raise ValueError('Deadline impossible')
    followers={k:[] for k in g}
    for k,parents in g.items():
        for p in parents: followers[p].append(k)
    result={}
    for k in reversed(dependency_order(g)):
        finish=min((result[c]['start'] for c in followers[k]),default=deadline);result[k]={'start':finish-durations[k],'finish':finish}
    return {k:result[k] for k in g}

def schedule_job_slack(graph,durations,*,deadline=None):
    a=schedule_earliest_times(graph,durations);b=schedule_latest_times(graph,durations,deadline=deadline)
    return {k:b[k]['start']-a[k]['start'] for k in a}

def schedule_critical_jobs(graph,durations):
    return tuple(k for k,v in schedule_job_slack(graph,durations).items() if v==0)

def schedule_parallel_peak(graph,durations):
    rows=schedule_earliest_times(graph,durations);events=[]
    for v in rows.values():
        if v['start']<v['finish']: events.extend(((v['start'],1),(v['finish'],-1)))
    active=peak=0
    for _,delta in sorted(events): active+=delta;peak=max(active,peak)
    return peak

def schedule_total_work(graph,durations):
    critical_path(graph,durations)
    return sum(durations.values())

def schedule_deadline_feasible(graph,durations,deadline):
    if type(deadline) is not int or deadline<0: raise ValueError('Invalid deadline')
    return critical_path(graph,durations)['duration']<=deadline

def schedule_parallel_plan(graph,durations):
    g=normalized_graph(graph);rows=schedule_earliest_times(g,durations);slack=schedule_job_slack(g,durations)
    return tuple({'job':k,**rows[k],'slack':slack[k]} for k in dependency_order(g))

def schedule_capacity_lower_bound(graph,durations,capacity):
    if type(capacity) is not int or capacity<1: raise ValueError('Invalid capacity')
    return max(critical_path(graph,durations)['duration'],-(-schedule_total_work(graph,durations)//capacity))

def schedule_dependency_report(graph,durations):
    return {'duration':critical_path(graph,durations)['duration'],'work':schedule_total_work(graph,durations),'peak':schedule_parallel_peak(graph,durations),'critical':schedule_critical_jobs(graph,durations),'jobs':schedule_parallel_plan(graph,durations)}

def graph_checkpoint_digest(run):
    import hashlib,json
    return hashlib.sha256(json.dumps(run.checkpoint(),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def graph_checkpoint_envelope(run):
    return {"checkpoint":run.checkpoint(),"digest":graph_checkpoint_digest(run)}

def graph_checkpoint_verified(envelope):
    import hmac
    if not isinstance(envelope,dict) or set(envelope)!={"checkpoint","digest"}:raise ValueError("Invalid envelope")
    run=JobGraphRun.restore(envelope["checkpoint"])
    expected=envelope["digest"]
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(graph_checkpoint_digest(run),expected):raise ValueError("Checkpoint changed")
    return run

def graph_recover_interrupted(run,*,confirmed=False):
    if confirmed is not True:raise PermissionError("Recovery confirmation required")
    clone=JobGraphRun.restore(run.checkpoint())
    interrupted=tuple(k for k,v in clone.states().items() if v=="running")
    for key in interrupted:clone.fail(key)
    return clone,interrupted

def graph_retry_selection(run,jobs,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(jobs,(str,bytes)):raise ValueError("Invalid retry budget")
    rows=tuple(islice(jobs,maximum+1));states=run.states()
    if len(rows)>maximum or len(set(rows))!=len(rows) or any(states.get(k)!="failed" for k in rows):raise ValueError("Invalid retry selection")
    return rows

def graph_retry_many(run,jobs,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=graph_retry_selection(run,jobs,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows):raise PermissionError("Retry denied")
    for k in rows:run.retry(k)
    return rows

def graph_checkpoint_changes(previous,current):
    if previous.graph!=current.graph:raise ValueError("Graph changed")
    a,b=previous.states(),current.states()
    return {k:{"previous":a[k],"current":b[k]} for k in a if a[k]!=b[k]}

def graph_checkpoint_cas(run,save,expected):
    from .orm_tools import sync_call
    if not callable(save):raise TypeError("Expected compare-and-swap callback")
    return sync_call(save,expected,graph_checkpoint_envelope(run)) is True

def graph_ready_handlers(run,handlers,capacity):
    if not isinstance(handlers,dict) or handlers.keys()!=run.graph.keys() or any(not callable(v) for v in handlers.values()):raise ValueError("Invalid handlers")
    return {k:handlers[k] for k in run.candidates(capacity)}

def graph_run_until_idle(run,handlers,*,capacity=1,max_steps=100):
    if type(max_steps) is not int or not 1<=max_steps<=1000:raise ValueError("Invalid step budget")
    result={}
    for _ in range(max_steps):
        if not graph_ready_handlers(run,handlers,capacity):break
        result.update(run.execute_ready(handlers,capacity=capacity))
    return {"results":result,"report":run.report()}


def schedule_bounded_capacity(graph,durations,*,capacity=1):
    g=normalized_graph(graph);critical_path(g,durations)
    if type(capacity) is not int or not 1<=capacity<=100:raise ValueError('Invalid capacity')
    rows={};workers=[0]*capacity
    for key in dependency_order(g):
        ready=max((rows[p]['finish'] for p in g[key]),default=0)
        start,worker=min((max(ready,v),i) for i,v in enumerate(workers));finish=start+durations[key]
        rows[key]={'job':key,'worker':worker,'start':start,'finish':finish};workers[worker]=finish
    return {'capacity':capacity,'jobs':tuple(rows.values())}

def schedule_bounded_validate(plan,graph,durations):
    g=normalized_graph(graph);critical_path(g,durations)
    if not isinstance(plan,dict) or set(plan)!={'capacity','jobs'} or type(plan['capacity']) is not int or not 1<=plan['capacity']<=100:raise ValueError('Invalid plan')
    rows={};workers=[0]*plan['capacity']
    for r in plan['jobs']:
        k,i,a,b=(r[v] for v in ('job','worker','start','finish'))
        if k not in g or k in rows or type(i) is not int or not 0<=i<len(workers) or type(a) is not int or type(b) is not int or a<workers[i] or b-a!=durations[k] or any(p not in rows or rows[p]['finish']>a for p in g[k]):raise ValueError('Invalid schedule')
        rows[k]=r;workers[i]=b
    if rows.keys()!=g.keys():raise ValueError('Incomplete schedule')
    return plan

def schedule_bounded_finish(plan):
    return max((v['finish'] for v in plan['jobs']),default=0)

def schedule_bounded_worker_load(plan):
    return {i:sum(v['finish']-v['start'] for v in plan['jobs'] if v['worker']==i) for i in range(plan['capacity'])}

def schedule_bounded_utilization(plan):
    from fractions import Fraction
    total=plan['capacity']*schedule_bounded_finish(plan)
    return Fraction(sum(schedule_bounded_worker_load(plan).values()),total) if total else None

def schedule_bounded_deadline(graph,durations,deadline,*,capacity=1):
    if type(deadline) is not int or deadline<0:raise ValueError('Invalid deadline')
    plan=schedule_bounded_capacity(graph,durations,capacity=capacity)
    return plan if schedule_bounded_finish(plan)<=deadline else None

def schedule_bounded_minimum(graph,durations,deadline,*,maximum=10):
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError('Invalid maximum')
    for capacity in range(1,maximum+1):
        plan=schedule_bounded_deadline(graph,durations,deadline,capacity=capacity)
        if plan is not None:return plan
    return None

def schedule_bounded_report(plan,graph,durations):
    schedule_bounded_validate(plan,graph,durations)
    return {'finish':schedule_bounded_finish(plan),'worker_load':schedule_bounded_worker_load(plan),'utilization':schedule_bounded_utilization(plan),'lower_bound':schedule_capacity_lower_bound(graph,durations,plan['capacity'])}

def schedule_bounded_require_deadline(plan,graph,durations,deadline):
    schedule_bounded_validate(plan,graph,durations)
    if type(deadline) is not int or deadline<schedule_bounded_finish(plan):raise ValueError('Deadline exceeded')
    return plan

def schedule_bounded_idle(plan):
    finish=schedule_bounded_finish(plan)
    return {k:finish-v for k,v in schedule_bounded_worker_load(plan).items()}


def recovery_checkpoint(run):
    row=run.checkpoint()
    return JobGraphRun.restore(row).checkpoint()

def recovery_abandoned(run):
    row=recovery_checkpoint(run)
    return tuple(row["running"])

def recovery_mark_abandoned(run):
    row=recovery_checkpoint(run)
    row["failed"].extend(row["running"])
    row["running"]=[]
    return JobGraphRun.restore(row)

def recovery_retry_candidates(run,allowed):
    row=recovery_checkpoint(run)
    if not isinstance(allowed,(tuple,list,set,frozenset)) or not set(allowed)<=run.graph.keys():raise ValueError("Invalid job selection")
    return tuple(k for k in row["failed"] if k in allowed)

def recovery_retry(run,allowed):
    copy=JobGraphRun.restore(recovery_checkpoint(run))
    for key in recovery_retry_candidates(copy,allowed):copy.retry(key)
    return copy

def recovery_plan(run,allowed,capacity):
    copy=recovery_retry(recovery_mark_abandoned(run),allowed)
    return {"checkpoint":copy.checkpoint(),"dispatch":copy.candidates(capacity)}

def recovery_require_graph(run,graph):
    if normalized_graph(graph)!=normalized_graph(run.graph):raise ValueError("Graph changed")
    return run

def recovery_checkpoint_digest(run):
    import json,hashlib
    return hashlib.sha256(json.dumps(recovery_checkpoint(run),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def recovery_compare_exchange(run,expected,allowed,capacity):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(recovery_checkpoint_digest(run),expected):raise RuntimeError("Checkpoint changed")
    return recovery_plan(run,allowed,capacity)

def recovery_save(run,allowed,capacity,save):
    from .orm_tools import sync_call
    digest=recovery_checkpoint_digest(run)
    plan=recovery_compare_exchange(run,digest,allowed,capacity)
    if sync_call(save,digest,plan["checkpoint"]) is not True:raise RuntimeError("Checkpoint conflict")
    return plan


def dependency_impact_report(graph,changed):
    """Identify downstream affected jobs in dependency and reverse order."""
    from itertools import islice
    graph=normalized_graph(graph)
    order=dependency_order(graph)
    if isinstance(changed,(str,bytes)):raise ValueError("Expected job inventory")
    changed=tuple(islice(changed,1001))
    if len(changed)>1000 or any(not isinstance(k,str) or k not in graph for k in changed) or len(set(changed))!=len(changed):
        raise ValueError("Invalid changed jobs")
    affected=set(changed)
    for name in order:
        if affected.intersection(graph[name]):
            affected.add(name)
    selected=tuple(name for name in order if name in affected)
    return {"changed":changed,"affected":selected,"downstream":tuple(k for k in selected if k not in changed),
            "reverse":tuple(reversed(selected))}
