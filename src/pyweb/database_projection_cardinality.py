"""Return projected records only when the requested cardinality is satisfied."""
from .database_query_projection_budget import project

class CardinalityError(ValueError):
    pass

def checked_projection(query,columns,*,minimum=0,maximum=1000):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=10000 or maximum==0:
        raise ValueError("Invalid projection cardinality")
    rows=project(query,columns,max_rows=maximum)
    if len(rows)<minimum:
        raise CardinalityError("Projection below minimum cardinality")
    return rows

def exactly_one(query,columns):
    return checked_projection(query,columns,minimum=1,maximum=1)[0]

def zero_or_one(query,columns):
    rows=checked_projection(query,columns,maximum=1)
    return rows[0] if rows else None
