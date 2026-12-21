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
