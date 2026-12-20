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
