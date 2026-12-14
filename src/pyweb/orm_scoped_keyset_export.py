from sqlalchemy import inspect
def export_pages(query,*,size=100,max_pages=100):
    if type(size) is not int or not 1<=size<=1000 or type(max_pages) is not int or not 1<=max_pages<=10000:raise ValueError("Invalid export budget")
    mapper=inspect(query.model)
    if len(mapper.primary_key)!=1:raise ValueError("Single primary key required")
    pk=mapper.primary_key[0]
    name=mapper.get_property_by_column(pk).key
    base=query._select().order_by(None).limit(None).offset(None)
    last=None
    for _ in range(max_pages):
        stmt=base.order_by(pk).limit(size)
        if last is not None:stmt=stmt.where(pk>last)
        rows=list(query.session.scalars(stmt).unique())
        if not rows:return
        yield rows
        last=getattr(rows[-1],name)
        if len(rows)<size:return
    if query.session.scalar(base.where(pk>last).with_only_columns(pk).limit(1)) is not None:raise ValueError("Page budget exceeded")
