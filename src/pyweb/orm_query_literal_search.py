from sqlalchemy import or_
def literal_search(statement,columns,term,*,case_sensitive=False):
    columns=tuple(columns)
    if not columns or len(columns)>20 or not isinstance(term,str) or not term or len(term)>256 or type(case_sensitive) is not bool:
        raise ValueError("Invalid search")
    escaped=term.replace("!","!!").replace("%","!%").replace("_","!_")
    pattern="%"+escaped+"%"
    return statement.where(or_(*(c.like(pattern,escape="!") if case_sensitive else c.ilike(pattern,escape="!") for c in columns)))
