from sqlalchemy import delete

def detach_rows(connection,table,parent_column,related_column,parent_id,related_ids):
    ids=tuple(dict.fromkeys(related_ids))
    if parent_id is None or None in ids or len(ids)>1000 or parent_column==related_column or parent_column not in table.c or related_column not in table.c:
        raise ValueError("Invalid pivot detachment")
    if not ids: return 0
    result=connection.execute(delete(table).where(table.c[parent_column]==parent_id,table.c[related_column].in_(ids)))
    return result.rowcount
