from sqlalchemy import update

def update_pivot(connection,table,parent_column,related_column,parent_id,related_id,values,*,allowed):
    if parent_column==related_column or parent_column not in table.c or related_column not in table.c or parent_id is None or related_id is None:
        raise ValueError("Invalid pivot identity")
    if not isinstance(values,dict) or not values or any(k not in allowed or k not in table.c or k in (parent_column,related_column) for k in values):
        raise ValueError("Invalid pivot attributes")
    result=connection.execute(update(table).where(table.c[parent_column]==parent_id,table.c[related_column]==related_id).values(**values))
    return result.rowcount
