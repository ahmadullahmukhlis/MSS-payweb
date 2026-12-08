from sqlalchemy import inspect

def nullability_mismatches(db,table,expected,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    if any(type(v) is not bool for v in expected.values()):raise ValueError("Expected boolean nullability")
    columns={c["name"]:c for c in inspector.get_columns(table,schema=schema)}
    return {name:{"expected":nullable,"actual":columns[name].get("nullable") if name in columns else None} for name,nullable in expected.items() if name not in columns or columns[name].get("nullable")!=nullable}
