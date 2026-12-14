"""Read-only schema probes suitable for the existing deployment readiness router."""
from sqlalchemy import inspect
from .deployment_health_probes import health_router
from .ecosystem_cli import schemas
def schema_report(db,groups):
    groups=tuple(groups)
    if not groups or len(groups)>20 or len(set(groups))!=len(groups):raise ValueError("Explicit unique schema groups required")
    models={model for group in groups for model in schemas(group)}
    differences=[]
    with db.engine.connect() as conn:
        inspector=inspect(conn)
        for model in sorted(models,key=lambda m:m.__table__.name):
            table=model.__table__
            if not inspector.has_table(table.name,schema=table.schema):
                differences.append({"table":table.name,"reason":"missing_table"});continue
            columns={column["name"]:column for column in inspector.get_columns(table.name,schema=table.schema)}
            missing=sorted(set(table.columns.keys())-columns.keys())
            nullable=sorted(c.name for c in table.columns if c.name in columns and not c.nullable and columns[c.name]["nullable"])
            primary=set(inspector.get_pk_constraint(table.name,schema=table.schema)["constrained_columns"] or [])
            if missing or nullable or primary!={c.name for c in table.primary_key.columns}:
                differences.append({"table":table.name,"reason":"incompatible_schema","missing_columns":missing,"nullable_columns":nullable,"primary_key_mismatch":primary!={c.name for c in table.primary_key.columns}})
    return {"ready":not differences,"differences":differences}
def readiness_router(db,groups,*,checks=None):
    groups=tuple(groups)
    if not groups or len(groups)>20 or len(set(groups))!=len(groups):raise ValueError("Explicit unique schema groups required")
    for group in groups:schemas(group)
    checks=dict(checks or {})
    if "ecosystem_schema" in checks:raise ValueError("Reserved check")
    checks["ecosystem_schema"]=lambda:schema_report(db,groups)["ready"]
    return health_router(db,checks,expose_checks=False)
