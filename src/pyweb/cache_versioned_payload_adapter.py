class VersionedPayloadCache:
    def __init__(self,cache,version):
        if type(version) is not int or not 1<=version<=2**31-1:raise ValueError("Invalid version")
        self.cache,self.version=cache,version
    def put(self,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        return self.cache.put(key,{"schema":self.version,"data":value},ttl)
    def get(self,key,default=None,*,migrate=None,ttl=60):
        if migrate is not None and not callable(migrate):raise ValueError("Invalid migration callback")
        value=self.cache.get(key)
        if not isinstance(value,dict) or set(value)!={"schema","data"} or type(value["schema"]) is not int or not 1<=value["schema"]<=2**31-1:return default
        old=value["schema"]
        if old==self.version:return value["data"]
        if migrate is None or old>self.version:return default
        if type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid TTL")
        from copy import deepcopy
        from .orm_tools import sync_call
        result=sync_call(migrate,old,deepcopy(value["data"]))
        self.put(key,result,ttl)
        return result
    def forget(self,key):return self.cache.forget(key)

    def pack(self,value):
        return {"schema":self.version,"data":value}

    def payload_version(self,key):
        raw=self.cache.get(key)
        if not isinstance(raw,dict) or set(raw)!={"schema","data"} or type(raw["schema"]) is not int or not 1<=raw["schema"]<=2**31-1:return None
        return raw["schema"]

    def contains(self,key):
        return self.payload_version(key)==self.version

    def with_version(self,version):
        return VersionedPayloadCache(self.cache,version)

    def get_many(self,keys,default=None):
        self._validate_keys(keys)
        return {key:self.get(key,default) for key in keys}

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or ttl<1:raise ValueError("Invalid batch")
        self._validate_keys(list(values))
        return {k:self.put(k,v,ttl) for k,v in values.items()}

    def forget_many(self,keys):
        self._validate_keys(keys)
        return {key:self.forget(key) for key in keys}

    def versions(self,keys):
        self._validate_keys(keys)
        return {key:self.payload_version(key) for key in keys}

    def stale_keys(self,keys):
        return tuple(k for k,v in self.versions(keys).items() if v is not None and v!=self.version)

    def migrate(self,key,previous,transform,*,ttl=60):
        if type(previous) is not int or not 1<=previous<self.version or not callable(transform) or type(ttl) is not int or ttl<1:raise ValueError("Invalid migration")
        raw=self.cache.get(key)
        if not isinstance(raw,dict) or type(raw.get("schema")) is not int or raw["schema"]!=previous or "data" not in raw:return False
        self.put(key,transform(raw["data"]),ttl)
        return True

    @staticmethod
    def _validate_keys(keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")

    def classify(self,key):
        version=self.payload_version(key)
        if version is None: return 'missing'
        return 'current' if version==self.version else 'older' if version<self.version else 'future'

    def current_keys(self,keys):
        self._validate_keys(keys)
        return [key for key in keys if self.classify(key)=='current']

    def older_keys(self,keys):
        self._validate_keys(keys)
        return [key for key in keys if self.classify(key)=='older']

    def future_keys(self,keys):
        self._validate_keys(keys)
        return [key for key in keys if self.classify(key)=='future']

    def missing_keys(self,keys):
        self._validate_keys(keys)
        return [key for key in keys if self.classify(key)=='missing']

    def require(self,key):
        sentinel=object()
        value=self.get(key,sentinel)
        if value is sentinel: raise KeyError(key)
        return value

    def unpack(self,payload):
        if not isinstance(payload,dict) or set(payload)!={'schema','data'} or type(payload['schema']) is not int or payload['schema']!=self.version: raise ValueError('incompatible payload')
        return payload['data']

    def get_or_load(self,key,loader,ttl=60):
        sentinel=object()
        value=self.get(key,sentinel)
        if value is not sentinel: return value
        value=loader()
        self.put(key,value,ttl=ttl)
        return value

    def migration_report(self,keys):
        self._validate_keys(keys)
        result={s:[] for s in ('current','older','future','missing')}
        for key in keys: result[self.classify(key)].append(key)
        return result

    def require_current(self,keys):
        self._validate_keys(keys)
        return {key:self.require(key) for key in keys}

def payload_schema_document(raw):
    if not isinstance(raw,dict) or set(raw)!={'schema','data'} or type(raw['schema']) is not int or not 1<=raw['schema']<=2**31-1: raise ValueError('Invalid schema payload')
    return dict(raw)

def payload_migration_steps(source,target,transforms):
    if type(source) is not int or type(target) is not int or not 1<=source<=target<=2**31-1 or target-source>1000 or not isinstance(transforms,dict) or len(transforms)>1000: raise ValueError('Invalid migration policy')
    if any(type(k) is not int or k<1 or not callable(v) for k,v in transforms.items()): raise ValueError('Invalid migrations')
    if any(k not in transforms for k in range(source,target)): raise ValueError('Missing migration')
    return tuple(transforms[k] for k in range(source,target))

def payload_upgrade_document(raw,target,transforms):
    from copy import deepcopy
    from .orm_tools import sync_call
    row=payload_schema_document(raw);value=deepcopy(row['data'])
    for step in payload_migration_steps(row['schema'],target,transforms): value=sync_call(step,value)
    return {'schema':target,'data':value}

def payload_migration_plan(adapter,keys,transforms):
    adapter._validate_keys(keys);result={}
    for key in keys:
        raw=adapter.cache.get(key)
        if raw is None: continue
        row=payload_schema_document(raw)
        if row['schema']<adapter.version:
            payload_migration_steps(row['schema'],adapter.version,transforms);result[key]=row
    return result

def payload_migration_preview(adapter,keys,transforms):
    rows=payload_migration_plan(adapter,keys,transforms)
    return {k:payload_upgrade_document(v,adapter.version,transforms) for k,v in rows.items()}

def payload_migration_apply(adapter,keys,transforms,*,ttl=60,lock):
    if type(ttl) is not int or not 1<=ttl<=2**31-1: raise ValueError('Invalid TTL')
    with lock:
        rows=payload_migration_preview(adapter,keys,transforms)
        for key,value in rows.items(): adapter.put(key,value['data'],ttl)
    return tuple(rows)

def payload_migration_authorized(adapter,keys,transforms,*,actor,authorize,ttl=60,lock):
    from .orm_tools import sync_call
    adapter._validate_keys(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys): raise PermissionError('Migration denied')
    return payload_migration_apply(adapter,keys,transforms,ttl=ttl,lock=lock)

def payload_migration_report(adapter,keys,transforms):
    rows=payload_migration_plan(adapter,keys,transforms)
    return {'target':adapter.version,'count':len(rows),'sources':{k:v['schema'] for k,v in rows.items()}}

def payload_require_current_document(adapter,key):
    raw=payload_schema_document(adapter.cache.get(key))
    if raw['schema']!=adapter.version: raise ValueError('Stale payload')
    return raw

def payload_checked_read(adapter,key,validate):
    from .orm_tools import sync_call
    if not callable(validate): raise TypeError('Expected validator')
    row=payload_require_current_document(adapter,key)
    if sync_call(validate,row['data']) is not True: raise ValueError('Payload rejected')
    return row['data']
