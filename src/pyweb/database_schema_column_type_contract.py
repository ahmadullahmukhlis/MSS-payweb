from sqlalchemy import inspect
def verify_column_types(db,table,expected,*,schema=None):
    inspector=inspect(db.engine)
    types={row["name"]:row["type"] for row in inspector.get_columns(table,schema=schema)}
    for name,type_class in expected.items():
        if not isinstance(type_class,type):raise TypeError("Expected SQLAlchemy type class")
        if name not in types or not isinstance(types[name],type_class):raise ValueError("Column type mismatch: "+name)
    return {name:str(types[name]) for name in expected}
