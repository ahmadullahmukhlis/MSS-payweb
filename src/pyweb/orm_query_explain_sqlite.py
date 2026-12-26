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

def plan_details(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>10000 or any(not isinstance(r,dict) or not isinstance(r.get("detail"),str) for r in rows): raise ValueError("Invalid plan")
    return tuple(r["detail"] for r in rows)

def plan_full_scans(rows):
    return tuple(d for d in plan_details(rows) if d.startswith("SCAN ") and " USING " not in d)

def plan_index_searches(rows):
    return tuple(d for d in plan_details(rows) if d.startswith("SEARCH ") and ("INDEX" in d or "USING INTEGER PRIMARY KEY" in d or "USING PRIMARY KEY" in d))

def plan_covering_indexes(rows):
    return tuple(d for d in plan_details(rows) if "USING COVERING INDEX " in d)

def plan_temp_sort(rows):
    return tuple(d for d in plan_details(rows) if "USE TEMP B-TREE" in d)

def plan_index_names(rows):
    import re
    return tuple(dict.fromkeys(m.group(1) for d in plan_details(rows) if (m:=re.search(r"USING (?:COVERING )?INDEX ([^ ]+)",d))))

def plan_summary(rows):
    return {"steps":len(plan_details(rows)),"full_scans":len(plan_full_scans(rows)),"index_searches":len(plan_index_searches(rows)),"temp_sort":len(plan_temp_sort(rows)),"indexes":plan_index_names(rows)}

def plan_require_indexes(rows,required):
    if not isinstance(required,(list,tuple)) or not set(required)<=set(plan_index_names(rows)): raise ValueError("Required index absent")
    return plan_summary(rows)

def plan_require_budget(rows,*,max_scans=0,max_sorts=0):
    if any(type(v) is not int or v<0 for v in (max_scans,max_sorts)): raise ValueError("Invalid plan budget")
    report=plan_summary(rows)
    if report["full_scans"]>max_scans or report["temp_sort"]>max_sorts: raise ValueError("Plan budget exceeded")
    return report

def explain_regression(before,after):
    a,b=map(plan_summary,(before,after))
    return {"added_scans":max(0,b["full_scans"]-a["full_scans"]),"added_sorts":max(0,b["temp_sort"]-a["temp_sort"]),"lost_indexes":tuple(k for k in a["indexes"] if k not in b["indexes"])}
