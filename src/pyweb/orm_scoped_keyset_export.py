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

def export_field_policy(query,fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError("Expected field selection")
    names=tuple(islice(fields,129))
    allowed=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not 1<=len(names)<=128 or any(not isinstance(k,str) or k not in allowed for k in names) or len(set(names))!=len(names):raise ValueError("Invalid export fields")
    return names

def export_projection(query,record,fields):
    return {k:getattr(record,k) for k in export_field_policy(query,fields)}

def export_projected_pages(query,fields,**options):
    names=export_field_policy(query,fields)
    for rows in export_pages(query,**options):yield tuple({key:getattr(row,key) for key in names} for row in rows)

def export_projected_rows(query,fields,**options):
    for page in export_projected_pages(query,fields,**options):yield from page

def export_csv_cell(value):
    if isinstance(value,str) and (value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n"))):return "'"+value
    return value

def export_csv_lines(query,fields,**options):
    import csv,io
    names=export_field_policy(query,fields)
    def encode(values):
        out=io.StringIO(newline="");csv.writer(out,lineterminator="\r\n").writerow(values);return out.getvalue()
    yield encode(names)
    for row in export_projected_rows(query,names,**options):yield encode(export_csv_cell(row[k]) for k in names)

def export_json_lines(query,fields,**options):
    import json
    from fastapi.encoders import jsonable_encoder
    for row in export_projected_rows(query,fields,**options):yield json.dumps(jsonable_encoder(row),ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n"

def export_byte_budget(chunks,*,maximum=10485760):
    if type(maximum) is not int or not 1<=maximum<=1073741824:raise ValueError("Invalid byte budget")
    total=0
    for chunk in chunks:
        if not isinstance(chunk,str):raise TypeError("Expected text chunk")
        raw=chunk.encode("utf-8");total+=len(raw)
        if total>maximum:raise ValueError("Export byte budget exceeded")
        yield raw

def export_authorized_rows(query,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    names=export_field_policy(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,query.model,k) is not True for k in names):raise PermissionError("Export denied")
    return export_projected_rows(query,names,**options)

def export_stream_response(query,fields,*,format="csv",actor,authorize,maximum=10485760,**options):
    from .orm_tools import sync_call
    from starlette.responses import StreamingResponse
    if type(maximum) is not int or not 1<=maximum<=1073741824:raise ValueError("Invalid byte budget")
    if format not in ("csv","ndjson"):raise ValueError("Unsupported export format")
    names=export_field_policy(query,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,query.model,k) is not True for k in names):raise PermissionError("Export denied")
    if format=="csv":chunks=export_csv_lines(query,names,**options);media="text/csv"
    elif format=="ndjson":chunks=export_json_lines(query,names,**options);media="application/x-ndjson"
    else:raise ValueError("Unsupported export format")
    return StreamingResponse(export_byte_budget(chunks,maximum=maximum),media_type=media,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
