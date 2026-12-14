from sqlalchemy import select,func
def verify_row_count(session,table,*,minimum=0,maximum=None):
    if type(minimum) is not int or minimum<0 or (maximum is not None and (type(maximum) is not int or maximum<minimum)):raise ValueError("Invalid count bounds")
    count=session.scalar(select(func.count()).select_from(table))
    if count<minimum or (maximum is not None and count>maximum):raise RuntimeError("Migration row count outside bounds")
    return count
