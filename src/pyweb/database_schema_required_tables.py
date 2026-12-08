from sqlalchemy import inspect

class SchemaContract:
    def __init__(self,requirements,*,schema=None):
        self.requirements={table:frozenset(columns) for table,columns in requirements.items()}
        self.schema=schema
    def check(self,db):
        inspector=inspect(db.engine)
        problems={}
        for table,columns in self.requirements.items():
            if not inspector.has_table(table,schema=self.schema):
                problems[table]={"missing_table":True}
                continue
            actual={column["name"] for column in inspector.get_columns(table,schema=self.schema)}
            missing=sorted(columns-actual)
            if missing:problems[table]={"missing_columns":missing}
        return problems
    def require(self,db):
        problems=self.check(db)
        if problems:raise RuntimeError("Database schema contract not met")
