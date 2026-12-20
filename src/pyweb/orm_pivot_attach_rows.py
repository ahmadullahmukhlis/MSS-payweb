from sqlalchemy import insert

def attach_rows(connection, table, parent_column, related_column, parent_id, related_ids):
    ids=tuple(dict.fromkeys(related_ids))
    if parent_id is None or None in ids or len(ids)>1000 or parent_column==related_column or parent_column not in table.c or related_column not in table.c:
        raise ValueError("Invalid pivot attachment")
    if not ids: return 0
    connection.execute(insert(table),[{parent_column:parent_id,related_column:key} for key in ids])
    return len(ids)
