from sqlalchemy import text

def explain(query):
    bind=query.session.get_bind()
    if bind.dialect.name!="sqlite":raise NotImplementedError("SQLite required")
    compiled=query._select().compile(dialect=bind.dialect,compile_kwargs={"render_postcompile":True})
    params=tuple(compiled.params[k] for k in compiled.positiontup)
    connection=query.session.connection()
    return [dict(row) for row in connection.exec_driver_sql("EXPLAIN QUERY PLAN "+str(compiled),params).mappings()]
