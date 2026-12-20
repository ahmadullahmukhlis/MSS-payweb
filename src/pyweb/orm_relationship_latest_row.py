from sqlalchemy import select,func

def latest_related_rows(table,foreign_key,order_column,tie_breaker,*,predicate=None):
    if foreign_key not in table.c or order_column not in table.c or tie_breaker not in table.c or "_relation_rank" in table.c:
        raise ValueError("Invalid relationship columns")
    rank=func.row_number().over(partition_by=table.c[foreign_key],order_by=(table.c[order_column].desc(),table.c[tie_breaker].desc())).label("_relation_rank")
    query=select(*table.c,rank)
    if predicate is not None: query=query.where(predicate)
    source=query.subquery()
    return select(*(source.c[column.key] for column in table.c)).where(source.c._relation_rank==1)
