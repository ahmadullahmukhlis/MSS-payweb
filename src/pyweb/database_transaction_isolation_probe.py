def isolation_level(db):
    with db.engine.connect() as connection:
        level=connection.get_isolation_level()
    if not isinstance(level,str) or not level:raise RuntimeError("Isolation unavailable")
    return level
def require_isolation(db,allowed):
    level=isolation_level(db)
    if level not in set(allowed):raise RuntimeError("Unexpected database isolation level")
    return level
