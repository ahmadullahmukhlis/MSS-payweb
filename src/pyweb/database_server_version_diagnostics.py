def server_version(db):
    with db.engine.connect() as connection:
        dialect=connection.dialect
        version=dialect.server_version_info
        return {"dialect":dialect.name,"driver":dialect.driver,"version":list(version) if version is not None else None}
