from sqlalchemy import inspect,select

def export_pages(query,*,size=100,max_pages=100,after=None,descending=False):
    if type(size) is not int or not 1<=size<=1000 or type(max_pages) is not int or not 1<=max_pages<=10000 or type(descending) is not bool:raise ValueError("Invalid export budget")
    mapper=inspect(query.model)
    if len(mapper.primary_key)!=1:raise ValueError("Single primary key required")
    pk=mapper.primary_key[0]
    name=mapper.get_property_by_column(pk).key
    base=query._select()
    if base._limit_clause is not None or base._offset_clause is not None:raise ValueError("Export requires an unpaginated scope")
    base=base.order_by(None)
    keys=base.with_only_columns(pk.label("export_key"),maintain_column_froms=True).distinct().subquery()
    key=keys.c.export_key
    last=after
    def page_keys(limit):
        stmt=select(key).order_by(key.desc() if descending else key.asc()).limit(limit)
        if last is not None:stmt=stmt.where(key<last if descending else key>last)
        return list(query.session.scalars(stmt))
    for _ in range(max_pages):
        ids=page_keys(size)
        if not ids:return
        rows=list(query.session.scalars(base.where(pk.in_(ids)).order_by(pk.desc() if descending else pk.asc())).unique())
        last=ids[-1]
        if rows:yield rows
        if len(ids)<size:return
    if page_keys(1):raise ValueError("Page budget exceeded")
