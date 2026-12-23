"""Export one bounded administrative resource page as safe CSV."""
import csv,io,math,unicodedata
from datetime import date,datetime
from decimal import Decimal
from .nova_resources import AdminResources

def _cell(value):
    if value is None:return ""
    if isinstance(value,(date,datetime)):value=value.isoformat()
    if isinstance(value,float) and not math.isfinite(value):raise ValueError("Non-finite export number")
    if isinstance(value,Decimal) and not value.is_finite():raise ValueError("Non-finite export number")
    if isinstance(value,(int,float,bool,Decimal)):return str(value)
    if not isinstance(value,str):raise ValueError("Unsupported export field type")
    if len(value)>32768:raise ValueError("Export field too large")
    stripped=value.lstrip()
    while stripped and (unicodedata.category(stripped[0]) in ("Cf","Cc") or stripped[0].isspace()):
        stripped=stripped[1:]
    if stripped.startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")):
        return "'"+value
    if "\x00" in value:raise ValueError("Invalid CSV cell")
    return value

def export_page(service,user,name,*,after=0,limit=100,max_bytes=2_000_000):
    if not isinstance(service,AdminResources):raise TypeError("Resource registry required")
    if type(max_bytes) is not int or not 1<=max_bytes<=2_000_000:raise ValueError("Invalid export budget")
    if user is None:raise PermissionError("Export denied")
    resource=service.resources.get(name)
    if resource is None or resource.authorize(user,"export") is not True:raise PermissionError("Export denied")
    result=service.page(user,name,after=after,limit=limit)
    output=io.StringIO(newline="")
    writer=csv.writer(output)
    writer.writerow(["record_id",*resource.fields])
    for row in result["data"]:
        writer.writerow([row["id"],*[_cell(row["fields"][f]) for f in resource.fields]])
        if output.tell()>max_bytes:raise ValueError("Export exceeds budget")
    raw=output.getvalue().encode("utf-8")
    if len(raw)>max_bytes:raise ValueError("Export exceeds budget")
    return {"content":raw,"next_after":result["next_after"]}

def csv_export_budget(*,page_size=100,max_pages=10,max_bytes=2000000):
    if type(page_size) is not int or not 1<=page_size<=100 or type(max_pages) is not int or not 1<=max_pages<=100 or type(max_bytes) is not int or not 1<=max_bytes<=2000000:raise ValueError('Invalid export budget')
    return dict(page_size=page_size,max_pages=max_pages,max_bytes=max_bytes)

def csv_export_fields(service,user,name,fields=None):
    if not isinstance(service,AdminResources):raise TypeError('Resource registry required')
    resource=service.resources.get(name)
    if user is None or resource is None or resource.authorize(user,'export') is not True:raise PermissionError('Export denied')
    selected=resource.fields if fields is None else fields
    if not isinstance(selected,(list,tuple)) or not selected or any(not isinstance(f,str) or f not in resource.fields or f=='record_id' for f in selected) or len(set(selected))!=len(selected):raise ValueError('Invalid export fields')
    return tuple(selected)

def csv_export_header(fields):
    if not isinstance(fields,(list,tuple)) or not fields or len(fields)>32 or any(not isinstance(f,str) or not f or f=='record_id' for f in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid fields')
    return ('record_id',*(_cell(f) for f in fields))

def csv_export_row(row,fields):
    csv_export_header(fields)
    if type(row['id']) is not int or not 1<=row['id']<2**63:raise ValueError('Invalid identity')
    return (row['id'],*(_cell(row['fields'][f]) for f in fields))

def csv_encode_row(row):
    output=io.StringIO(newline='');csv.writer(output).writerow(row)
    return output.getvalue().encode('utf-8')

def csv_export_page_rows(service,user,name,*,fields=None,after=0,limit=100):
    selected=csv_export_fields(service,user,name,fields);csv_export_budget(page_size=limit)
    if type(after) is not int or not 0<=after<2**63:raise ValueError('Invalid cursor')
    page=service.page(user,name,after=after,limit=limit);rows=tuple(csv_export_row(row,selected) for row in page['data']);ids=[row[0] for row in rows];cursor=page['next_after']
    if len(rows)>limit or ids!=sorted(set(ids)) or any(i<=after for i in ids) or cursor is not None and (not ids or type(cursor) is not int or cursor!=ids[-1]):raise ValueError('Invalid page progression')
    return {'rows':rows,'next_after':cursor}

def export_pages(service,user,name,*,fields=None,after=0,page_size=100,max_pages=10,max_bytes=2000000):
    csv_export_budget(page_size=page_size,max_pages=max_pages,max_bytes=max_bytes);selected=csv_export_fields(service,user,name,fields)
    content=bytearray(csv_encode_row(csv_export_header(selected)));count=0;pages=0;cursor=after
    if len(content)>max_bytes:raise ValueError('Export exceeds budget')
    for _ in range(max_pages):
        page=csv_export_page_rows(service,user,name,fields=selected,after=cursor,limit=page_size);pages+=1
        for row in page['rows']:
            encoded=csv_encode_row(row)
            if len(content)+len(encoded)>max_bytes:raise ValueError('Export exceeds budget')
            content.extend(encoded);count+=1
        cursor=page['next_after']
        if cursor is None:break
    return {'content':bytes(content),'rows':count,'pages':pages,'next_after':cursor}

def export_selected_fields(service,user,name,fields,**options):
    return export_pages(service,user,name,fields=fields,**options)

def export_metadata(result):
    import hashlib
    return {'rows':result['rows'],'pages':result['pages'],'bytes':len(result['content']),'sha256':hashlib.sha256(result['content']).hexdigest(),'complete':result['next_after'] is None}

def require_complete_export(service,user,name,**options):
    result=export_pages(service,user,name,**options)
    if result['next_after'] is not None:raise RuntimeError('Export page budget exhausted')
    return result
