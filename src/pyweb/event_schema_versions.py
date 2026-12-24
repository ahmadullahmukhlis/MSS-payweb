from collections.abc import Mapping
from copy import deepcopy

class EventSchemaVersions:
    def __init__(self):
        self._steps={}
    def register(self,name,source,transform):
        if not isinstance(name,str) or not name or type(source) is not int or source<1 or not callable(transform): raise ValueError("Invalid schema migration")
        key=(name,source)
        if key in self._steps: raise ValueError("Migration already registered")
        self._steps[key]=transform
    def upgrade(self,name,payload,source,target):
        if not isinstance(name,str) or not name or not isinstance(payload,Mapping) or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000: raise ValueError("Invalid upgrade")
        steps=[self._steps.get((name,version)) for version in range(source,target)]
        if any(step is None for step in steps): raise ValueError("Missing schema migration")
        result=deepcopy(dict(payload))
        for step in steps:
            from .orm_tools import sync_call
            result=sync_call(step,result)
            if not isinstance(result,Mapping): raise TypeError("Migration must return mapping")
            result=deepcopy(dict(result))
        return result
    def sources(self,name):
        return tuple(sorted(version for event,version in self._steps if event==name))

    def can_upgrade(self,name,source,target):
        if not isinstance(name,str) or not name or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000:raise ValueError("Invalid upgrade")
        return all((name,version) in self._steps for version in range(source,target))

    def events(self):
        return tuple(sorted({name for name,_ in self._steps}))

    def has(self,name,source):
        return (name,source) in self._steps

    def unregister(self,name,source):
        return self._steps.pop((name,source),None) is not None

    def forget(self,name):
        keys=tuple(key for key in self._steps if key[0]==name)
        for key in keys: del self._steps[key]
        return len(keys)

    def clear(self):
        count=len(self._steps);self._steps.clear();return count

    def catalog(self):
        return {name:self.sources(name) for name in self.events()}

    def missing_steps(self,name,source,target):
        if not isinstance(name,str) or not name or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000: raise ValueError('Invalid upgrade')
        return tuple(v for v in range(source,target) if not self.has(name,v))

    def reachable_version(self,name,source,*,maximum=1000):
        if type(source) is not int or source<1 or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid version budget')
        for version in range(source,source+maximum):
            if not self.has(name,version): return version
        return source+maximum

    def upgrade_latest(self,name,payload,source):
        target=self.reachable_version(name,source)
        return {'version':target,'payload':self.upgrade(name,payload,source,target)}

    def register_chain(self,name,source,transforms):
        if not isinstance(name,str) or not name or type(source) is not int or source<1 or not isinstance(transforms,(list,tuple)) or not 1<=len(transforms)<=1000 or any(not callable(fn) for fn in transforms): raise ValueError('Invalid migration chain')
        keys=tuple((name,source+i) for i in range(len(transforms)))
        if any(key in self._steps for key in keys): raise ValueError('Duplicate migration')
        self._steps.update(zip(keys,transforms))


    def count(self):
        return len(self._steps)

    def transform_for(self,name,source):
        return self._steps[(name,source)]

    def replace(self,name,source,transform):
        if not callable(transform): raise TypeError('Expected transform')
        if (name,source) not in self._steps: raise KeyError((name,source))
        self._steps[(name,source)]=transform

    def register_many(self,entries):
        from itertools import islice
        rows=tuple(islice(entries,1001))
        if len(rows)>1000: raise ValueError('Too many migrations')
        staged=EventSchemaVersions(); staged._steps=dict(self._steps)
        for name,source,transform in rows: staged.register(name,source,transform)
        self._steps=staged._steps
        return len(rows)

    def select(self,names):
        if not isinstance(names,(tuple,list)) or any(not isinstance(n,str) for n in names): raise ValueError('Invalid events')
        if not set(names)<=set(self.events()): raise KeyError('Unknown event')
        result=EventSchemaVersions(); result._steps={k:f for k,f in self._steps.items() if k[0] in names}
        return result

    def versions(self,name):
        return tuple(sorted({n for source in self.sources(name) for n in (source,source+1)}))

    def gaps(self,name,*,maximum=1000):
        sources=self.sources(name)
        if not sources: return ()
        if type(maximum) is not int or not 1<=maximum<=1000 or sources[-1]-sources[0]+1>maximum: raise ValueError('Invalid version budget')
        return self.missing_steps(name,sources[0],sources[-1]+1)

    def upgrade_trace(self,name,payload,source,target):
        if not isinstance(payload,Mapping) or not self.can_upgrade(name,source,target): raise ValueError('Invalid upgrade')
        result=deepcopy(dict(payload)); trace=[{'version':source,'payload':deepcopy(result)}]
        steps=event_migration_copy(self)
        for version in range(source,target):
            result=steps.upgrade(name,result,version,version+1)
            trace.append({'version':version+1,'payload':deepcopy(result)})
        return tuple(trace)

    def require_contiguous(self,name):
        if self.gaps(name): raise ValueError('Migration gaps')
        return self

    def unregister_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>1000: raise ValueError('Invalid selection')
        if any(not isinstance(k,(tuple,list)) or len(k)!=2 or not isinstance(k[0],str) or type(k[1]) is not int or k[1]<1 for k in keys): raise ValueError('Invalid migration key')
        return sum(self.unregister(*k) for k in keys)


def event_version_plan(registry,name,source,target):
    missing=registry.missing_steps(name,source,target)
    return {'source':source,'target':target,'steps':tuple(range(source,target)),'missing':missing,'ready':not missing}


def event_version_require(registry,name,source,target):
    row=event_version_plan(registry,name,source,target)
    if not row['ready']: raise ValueError('Missing schema migration')
    return row


def event_version_document(name,version,payload):
    if not isinstance(name,str) or not name or type(version) is not int or version<1 or not isinstance(payload,Mapping): raise ValueError('Invalid event document')
    return {'name':name,'version':version,'payload':deepcopy(dict(payload))}


def upgrade_event_document(registry,document,target):
    if not isinstance(document,dict) or set(document)!={'name','version','payload'}: raise ValueError('Invalid event document')
    row=event_version_document(**document)
    return event_version_document(row['name'],target,registry.upgrade(row['name'],row['payload'],row['version'],target))


def upgrade_event_batch(registry,documents,targets,*,maximum=100):
    from itertools import islice
    if not isinstance(targets,Mapping) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    registry=event_migration_copy(registry)
    targets=dict(targets)
    rows=tuple(islice(documents,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch exceeds budget')
    prepared=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'name','version','payload'} or row['name'] not in targets: raise ValueError('Unknown event target')
        event_version_require(registry,row['name'],row['version'],targets[row['name']]);prepared.append(event_version_document(**row))
    return tuple(upgrade_event_document(registry,row,targets[row['name']]) for row in prepared)


def upgrade_event_latest(registry,document):
    if not isinstance(document,dict) or set(document)!={'name','version','payload'}: raise ValueError('Invalid event')
    return upgrade_event_document(registry,document,registry.reachable_version(document['name'],document['version']))


def event_migration_handler(registry,name,target,handler):
    from .orm_tools import sync_call
    if not callable(handler): raise TypeError('Expected handler')
    def receive(document):
        if not isinstance(document,dict) or document.get('name')!=name: raise ValueError('Unexpected event')
        return sync_call(handler,upgrade_event_document(registry,document,target)['payload'])
    return receive


def event_migration_catalog_diff(before,after):
    a,b=before.catalog(),after.catalog()
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def event_migration_copy(registry):
    result=EventSchemaVersions()
    for (name,source),transform in registry._steps.items(): result.register(name,source,transform)
    return result


def event_migration_compose(*registries):
    if not 1<=len(registries)<=32 or any(not isinstance(v,EventSchemaVersions) for v in registries): raise ValueError('Invalid migration registries')
    result=EventSchemaVersions()
    for registry in registries:
        for (name,source),transform in registry._steps.items(): result.register(name,source,transform)
    return result

def event_version_validator(validators,name,version):
    if not isinstance(validators,Mapping) or len(validators)>1000 or any(not isinstance(k,tuple) or len(k)!=2 or not isinstance(k[0],str) or type(k[1]) is not int or k[1]<1 or not callable(v) for k,v in validators.items()): raise ValueError('Invalid validators')
    try: return validators[(name,version)]
    except KeyError: raise ValueError('Missing version validator') from None

def validate_event_version_payload(document,validators):
    from .orm_tools import sync_call
    if not isinstance(document,dict) or set(document)!={'name','version','payload'}: raise ValueError('Invalid document')
    row=event_version_document(**document);fn=event_version_validator(validators,row['name'],row['version'])
    if sync_call(fn,deepcopy(row['payload'])) is not True: raise ValueError('Invalid version payload')
    return row

def event_version_validation_plan(registry,document,target,validators):
    row=event_version_document(**document);plan=event_version_require(registry,row['name'],row['version'],target)
    for version in range(row['version'],target+1): event_version_validator(validators,row['name'],version)
    return plan

def upgrade_validated_event(registry,document,target,validators):
    registry=event_migration_copy(registry)
    validators=dict(validators)
    plan=event_version_validation_plan(registry,document,target,validators);row=validate_event_version_payload(document,validators)
    for version in plan['steps']: row=validate_event_version_payload(upgrade_event_document(registry,row,version+1),validators)
    return row

def upgrade_validated_batch(registry,documents,targets,validators,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(targets,Mapping): raise ValueError('Invalid batch')
    rows=tuple(islice(documents,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch exceeded')
    registry=event_migration_copy(registry)
    targets=dict(targets);validators=dict(validators)
    prepared=[event_version_document(**row) for row in rows]
    for row in prepared:event_version_validation_plan(registry,row,targets[row['name']],validators)
    return tuple(upgrade_validated_event(registry,row,targets[row['name']],validators) for row in prepared)

def event_migration_validator_report(registry,name,source,target,validators):
    plan=event_version_plan(registry,name,source,target);missing=[]
    for v in range(source,target+1):
        try: event_version_validator(validators,name,v)
        except ValueError: missing.append(v)
    return {**plan,'missing_validators':tuple(missing),'ready':plan['ready'] and not missing}

def event_version_require_target(document,name,target):
    row=event_version_document(**document)
    if row['name']!=name or row['version']!=target: raise ValueError('Unexpected version')
    return row

def event_version_batch_counts(documents,*,maximum=1000):
    from itertools import islice
    from collections import Counter
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(documents,maximum+1))
    if len(rows)>maximum: raise ValueError('Budget exceeded')
    return dict(Counter((v['name'],v['version']) for v in map(lambda row:event_version_document(**row),rows)))

def event_version_schema_coverage(registry,targets,validators):
    if not isinstance(targets,Mapping) or len(targets)>1000: raise ValueError('Invalid targets')
    return {name:event_migration_validator_report(registry,name,1,target,validators) for name,target in targets.items()}

def validated_migration_handler(registry,name,target,validators,handler):
    from .orm_tools import sync_call
    if not callable(handler): raise TypeError('Expected handler')
    def receive(document):
        if document.get('name')!=name: raise ValueError('Unexpected event')
        return sync_call(handler,upgrade_validated_event(registry,document,target,validators)['payload'])
    return receive

def event_target_inventory(targets):
    if not isinstance(targets,Mapping) or not 1<=len(targets)<=1000 or any(not isinstance(k,str) or not k or type(v) is not int or v<1 for k,v in targets.items()):raise ValueError('Invalid targets')
    return dict(targets)

def event_target_require(document,targets):
    row=event_version_document(**document);targets=event_target_inventory(targets)
    if row['name'] not in targets or row['version']>targets[row['name']]:raise ValueError('Unsupported version')
    return targets[row['name']]

def event_upgrade_admission_plan(registry,documents,targets,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid budget')
    targets=event_target_inventory(targets);rows=tuple(islice(documents,maximum+1))
    if len(rows)>maximum:raise ValueError('Batch exceeded')
    return tuple({'index':i,'name':v['name'],**event_version_require(registry,v['name'],v['version'],event_target_require(v,targets))} for i,v in enumerate(rows))

def event_upgrade_step_budget(registry,documents,targets,*,max_steps,maximum=100):
    if type(max_steps) is not int or max_steps<0:raise ValueError('Invalid step budget')
    rows=event_upgrade_admission_plan(registry,documents,targets,maximum=maximum)
    if sum(len(v['steps']) for v in rows)>max_steps:raise ValueError('Migration budget exceeded')
    return rows

def event_upgrade_budgeted(registry,documents,targets,*,max_steps,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid budget')
    rows=tuple(islice(documents,maximum+1));event_upgrade_step_budget(registry,rows,targets,max_steps=max_steps,maximum=maximum)
    return upgrade_event_batch(registry,rows,targets,maximum=maximum)

def event_upgrade_authorized(registry,documents,targets,*,actor,authorize,maximum=100):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid budget')
    registry=event_migration_copy(registry);targets=event_target_inventory(targets)
    rows=tuple(islice(documents,maximum+1));plan=event_upgrade_admission_plan(registry,rows,targets,maximum=maximum)
    rows=tuple(event_version_document(**row) for row in rows)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r['name'],r['target']) is not True for r in plan):raise PermissionError('Migration denied')
    return upgrade_event_batch(registry,rows,targets,maximum=maximum)

def event_target_digest(targets):
    import hashlib,json
    return hashlib.sha256(json.dumps(event_target_inventory(targets),sort_keys=True).encode()).hexdigest()

def event_target_verify(targets,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(event_target_digest(targets),digest):raise ValueError('Target mismatch')
    return event_target_inventory(targets)

def event_target_require_monotonic(before,after):
    a,b=map(event_target_inventory,(before,after))
    if not a.keys()<=b.keys() or any(b[k]<v for k,v in a.items()):raise ValueError('Schema regression')
    return b

def event_upgrade_admission_report(registry,documents,targets,*,maximum=100):
    rows=event_upgrade_admission_plan(registry,documents,targets,maximum=maximum)
    return {'documents':len(rows),'steps':sum(len(v['steps']) for v in rows),'upgraded':sum(v['source']!=v['target'] for v in rows)}
