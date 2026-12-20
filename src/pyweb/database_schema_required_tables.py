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
