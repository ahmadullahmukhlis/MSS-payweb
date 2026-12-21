from sqlalchemy import inspect
from itertools import islice
from collections.abc import Mapping

def _identifier(value):
    return isinstance(value,str) and 1<=len(value)<=256 and bool(value.strip()) and value.isprintable()

class SchemaContract:
    def __init__(self,requirements,*,schema=None,max_tables=1000,max_columns=1000,allow_views=False):
        if type(allow_views) is not bool or any(type(v) is not int or not 1<=v<=10000 for v in (max_tables,max_columns)):
            raise ValueError("Invalid schema budget")
        if schema is not None and not _identifier(schema):
            raise ValueError("Invalid schema name")
        if not isinstance(requirements,Mapping) or len(requirements)>max_tables:
            raise ValueError("Invalid table inventory")
        self.requirements={}
        for table,columns in requirements.items():
            if not _identifier(table) or isinstance(columns,(str,bytes)):
                raise ValueError("Invalid table contract")
            try:
                values=list(islice(columns,max_columns+1))
            except TypeError as exc:
                raise ValueError("Invalid column inventory") from exc
            if len(values)>max_columns or any(not _identifier(c) for c in values) or len(set(values))!=len(values):
                raise ValueError("Invalid column contract")
            self.requirements[table]=frozenset(values)
        self.schema,self.allow_views=schema,allow_views
    def check(self,db):
        inspector=inspect(db.engine)
        tables=None if self.allow_views else set(inspector.get_table_names(schema=self.schema))
        problems={}
        for table,columns in self.requirements.items():
            if (tables is not None and table not in tables) or not inspector.has_table(table,schema=self.schema):
                problems[table]={"missing_table":True}
                continue
            actual={column["name"] for column in inspector.get_columns(table,schema=self.schema)}
            missing=sorted(columns-actual)
            if missing:problems[table]={"missing_columns":missing}
        return problems
    def require(self,db):
        problems=self.check(db)
        if problems:raise RuntimeError("Database schema contract not met")

    def tables(self):
        return tuple(sorted(self.requirements))

    def columns(self,table):
        return tuple(sorted(self.requirements[table]))

    def with_table(self,table,columns):
        return SchemaContract({**self.requirements,table:columns},schema=self.schema,allow_views=self.allow_views)

    def without_table(self,table):
        if table not in self.requirements: raise KeyError(table)
        return SchemaContract({k:v for k,v in self.requirements.items() if k!=table},schema=self.schema,allow_views=self.allow_views)

    def with_columns(self,table,columns):
        if table not in self.requirements: raise KeyError(table)
        return self.with_table(table,self.requirements[table]|SchemaContract({table:columns}).requirements[table])

    def merge(self,other):
        if not isinstance(other,SchemaContract) or other.schema!=self.schema or other.allow_views!=self.allow_views: raise ValueError('Incompatible schema contracts')
        return SchemaContract({k:self.requirements.get(k,frozenset())|other.requirements.get(k,frozenset()) for k in self.requirements.keys()|other.requirements.keys()},schema=self.schema,allow_views=self.allow_views)

    def as_dict(self):
        return {'schema':self.schema,'allow_views':self.allow_views,'requirements':{k:list(self.columns(k)) for k in self.tables()}}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!={'schema','allow_views','requirements'}: raise ValueError('Invalid schema contract')
        return cls(**data)

    def ready(self,db):
        return not self.check(db)

    def report(self,db):
        problems=self.check(db)
        return {'ready':not problems,'tables':len(self.requirements),'columns':sum(map(len,self.requirements.values())),'problems':problems}


def schema_contract_from_metadata(metadata,*,schema=None):
    from sqlalchemy import MetaData
    if not isinstance(metadata,MetaData): raise TypeError('Expected metadata')
    return SchemaContract({t.name:tuple(c.name for c in t.columns) for t in metadata.tables.values() if t.schema==schema},schema=schema)


def schema_contract_subset(contract,tables):
    if not isinstance(tables,(list,tuple)) or len(tables)>1000 or not set(tables)<=contract.requirements.keys(): raise ValueError('Invalid table selection')
    return SchemaContract({k:contract.requirements[k] for k in tables},schema=contract.schema,allow_views=contract.allow_views)


def schema_contract_changes(before,after):
    if before.schema!=after.schema or before.allow_views!=after.allow_views: raise ValueError('Incompatible contracts')
    a,b=before.requirements,after.requirements
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def schema_contract_json(contract):
    import json
    return json.dumps(contract.as_dict(),sort_keys=True,separators=(',',':'))


def schema_contract_from_json(raw):
    import json
    if not isinstance(raw,str) or len(raw)>1048576: raise ValueError('Invalid contract document')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate key')
            result[k]=v
        return result
    return SchemaContract.from_dict(json.loads(raw,object_pairs_hook=pairs))


def schema_contract_digest(contract):
    import hashlib
    return hashlib.sha256(schema_contract_json(contract).encode()).hexdigest()


def schema_contract_check_many(db,contracts):
    if not isinstance(contracts,Mapping) or len(contracts)>100 or any(not isinstance(v,SchemaContract) for v in contracts.values()): raise ValueError('Invalid contracts')
    return {k:v.report(db) for k,v in contracts.items()}


def schema_contract_require_many(db,contracts):
    rows=schema_contract_check_many(db,contracts)
    if any(not v['ready'] for v in rows.values()): raise RuntimeError('Schema contracts failed')
    return rows


def schema_contract_gate(db,contract):
    return lambda:contract.ready(db)


def schema_contract_missing_tables(contract,db):
    return tuple(sorted(k for k,v in contract.check(db).items() if v.get('missing_table')))
