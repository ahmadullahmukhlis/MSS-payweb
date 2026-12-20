from sqlalchemy import text

def explain(query,*,max_rows=1000,details_only=False):
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(details_only) is not bool:raise ValueError("Invalid explain policy")
    bind=query.session.get_bind()
    if bind.dialect.name!="sqlite":raise NotImplementedError("SQLite required")
    compiled=query._select().compile(dialect=bind.dialect,compile_kwargs={"render_postcompile":True})
    params=tuple(compiled.params[k] for k in compiled.positiontup)
    connection=query.session.connection()
    result=connection.exec_driver_sql("EXPLAIN QUERY PLAN "+str(compiled),params)
    try:
        rows=result.mappings().fetchmany(max_rows+1)
        if len(rows)>max_rows:raise ValueError("Query plan exceeds row budget")
        return [row["detail"] for row in rows] if details_only else [dict(row) for row in rows]
    finally:result.close()
