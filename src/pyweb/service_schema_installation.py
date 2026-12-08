from sqlalchemy import inspect
from .database import Model

def install_tables(db,models):
    tables=[]
    for model in models:
        if not isinstance(model,type) or not issubclass(model,Model) or not hasattr(model,"__table__"):
            raise TypeError("Expected mapped framework model")
        tables.append(model.__table__)
    if not tables or len(tables)>100:raise ValueError("Invalid table selection")
    if any(t.metadata is not Model.metadata for t in tables):raise ValueError("Unexpected metadata")
    Model.metadata.create_all(db.engine,tables=tables,checkfirst=True)
    return sorted({t.name for t in tables})

def missing_tables(db,models):
    inspector=inspect(db.engine)
    return sorted({m.__table__.name for m in models if not inspector.has_table(m.__table__.name,schema=m.__table__.schema)})
