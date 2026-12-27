"""Read-only schema probes suitable for the existing deployment readiness router."""
from itertools import islice
from sqlalchemy import inspect
from .deployment_health_probes import health_router
from .ecosystem_cli import schemas
def _groups(groups):
    if isinstance(groups,(str,bytes)):
        raise ValueError("Expected schema group sequence")
    groups=tuple(islice(groups,21))
    if not groups or len(groups)>20 or any(not isinstance(g,str) or not g for g in groups) or len(set(groups))!=len(groups):
        raise ValueError("Explicit unique schema groups required")
    return groups

def schema_report(db,groups):
    groups=_groups(groups)
    models={model for group in groups for model in schemas(group)}
    differences=[]
    with db.engine.connect() as conn:
        inspector=inspect(conn)
        for model in sorted(models,key=lambda m:(m.__table__.schema or "",m.__table__.name)):
            table=model.__table__
            if not inspector.has_table(table.name,schema=table.schema):
                differences.append({"table":table.name,"reason":"missing_table"});continue
            columns={column["name"]:column for column in inspector.get_columns(table.name,schema=table.schema)}
            missing=sorted(set(table.columns.keys())-columns.keys())
            nullable=sorted(c.name for c in table.columns if c.name in columns and not c.nullable and columns[c.name]["nullable"])
            primary=tuple(inspector.get_pk_constraint(table.name,schema=table.schema)["constrained_columns"] or [])
            if missing or nullable or primary!=tuple(c.name for c in table.primary_key.columns):
                differences.append({"table":table.name,"reason":"incompatible_schema","missing_columns":missing,"nullable_columns":nullable,"primary_key_mismatch":primary!=tuple(c.name for c in table.primary_key.columns)})
    return {"ready":not differences,"differences":differences}
def readiness_router(db,groups,*,checks=None):
    groups=_groups(groups)
    for group in groups:schemas(group)
    checks=dict(checks or {})
    if "ecosystem_schema" in checks:raise ValueError("Reserved check")
    checks["ecosystem_schema"]=lambda:schema_report(db,groups)["ready"]
    return health_router(db,checks,expose_checks=False)
