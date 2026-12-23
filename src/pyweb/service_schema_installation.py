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

def service_model_tables(models):
    from itertools import islice
    rows=tuple(islice(models,101))
    if not 1<=len(rows)<=100 or any(not isinstance(m,type) or not issubclass(m,Model) or not hasattr(m,"__table__") or m.__table__.metadata is not Model.metadata for m in rows): raise ValueError("Invalid models")
    tables=tuple(m.__table__ for m in rows)
    if len(set(tables))!=len(tables): raise ValueError("Duplicate model")
    return tables

def service_table_names(models):
    return tuple(t.fullname for t in service_model_tables(models))

def service_table_dependencies(models):
    tables=service_model_tables(models)
    return {t.fullname:tuple(sorted({fk.column.table.fullname for fk in t.foreign_keys if fk.column.table is not t})) for t in tables}

def service_missing_dependencies(db,models):
    tables=service_model_tables(models);selected=set(tables);inspector=inspect(db.engine)
    return tuple(sorted({fk.column.table.fullname for t in tables for fk in t.foreign_keys if fk.column.table not in selected and not inspector.has_table(fk.column.table.name,schema=fk.column.table.schema)}))

def service_install_plan(db,models):
    tables=service_model_tables(models);inspector=inspect(db.engine)
    return {"existing":tuple(t.fullname for t in tables if inspector.has_table(t.name,schema=t.schema)),"missing":tuple(t.fullname for t in tables if not inspector.has_table(t.name,schema=t.schema))}

def service_require_dependencies(db,models):
    rows=tuple(models)
    if service_missing_dependencies(db,rows): raise ValueError("Missing service dependencies")
    return service_table_names(rows)

def service_install_checked(db,models):
    tables=service_model_tables(models);rows=tuple(models) if isinstance(models,(list,tuple)) else None
    if rows is None: raise ValueError("Explicit model list required")
    service_require_dependencies(db,rows)
    Model.metadata.create_all(db.engine,tables=list(tables),checkfirst=True)
    return service_install_plan(db,rows)

def service_schema_columns(models):
    return {t.fullname:tuple(c.name for c in t.columns) for t in service_model_tables(models)}

def service_schema_missing_columns(db,models):
    inspector=inspect(db.engine);result={}
    for t in service_model_tables(models):
        actual={c["name"] for c in inspector.get_columns(t.name,schema=t.schema)} if inspector.has_table(t.name,schema=t.schema) else set()
        missing=tuple(c.name for c in t.columns if c.name not in actual)
        if missing: result[t.fullname]=missing
    return result

def service_schema_ready(db,models):
    return not service_schema_missing_columns(db,models)
