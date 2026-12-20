from sqlalchemy import inspect
from collections.abc import Mapping
from itertools import islice

class SchemaContract:
    def __init__(self,requirements,*,schema=None,allow_views=False):
        if not isinstance(requirements,Mapping) or len(requirements)>1000 or type(allow_views) is not bool:raise ValueError("Invalid schema contract")
        self.requirements={}
        for table,columns in requirements.items():
            if not isinstance(table,str) or not 1<=len(table)<=256 or isinstance(columns,(str,bytes)):raise ValueError("Invalid table contract")
            names=tuple(islice(columns,1001))
            if len(names)>1000 or any(not isinstance(n,str) or not 1<=len(n)<=256 for n in names):raise ValueError("Invalid column contract")
            self.requirements[table]=frozenset(names)
        if schema is not None and (not isinstance(schema,str) or not schema or len(schema)>256):raise ValueError("Invalid schema")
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
