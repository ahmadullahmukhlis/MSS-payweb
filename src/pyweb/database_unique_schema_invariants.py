from sqlalchemy import inspect
def missing_unique(db,table,required,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    expected={frozenset(columns) for columns in required}
    if any(not cols for cols in expected):raise ValueError("Empty unique key")
    actual={frozenset(row.get("column_names") or ()) for row in inspector.get_unique_constraints(table,schema=schema)}
    actual.add(frozenset(inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or ()))
    return sorted(sorted(cols) for cols in expected-actual)
