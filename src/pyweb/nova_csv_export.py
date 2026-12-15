"""Export one bounded administrative resource page as safe CSV."""
import csv,io,math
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
    if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")):
        return "'"+value
    return value

def export_page(service,user,name,*,after=0,limit=100):
    if not isinstance(service,AdminResources):raise TypeError("Resource registry required")
    if user is None:raise PermissionError("Export denied")
    resource=service.resources.get(name)
    if resource is None or resource.authorize(user,"export") is not True:raise PermissionError("Export denied")
    result=service.page(user,name,after=after,limit=limit)
    output=io.StringIO(newline="")
    writer=csv.writer(output)
    writer.writerow(["record_id",*resource.fields])
    for row in result["data"]:
        writer.writerow([row["id"],*[_cell(row["fields"][f]) for f in resource.fields]])
        if output.tell()>2_000_000:raise ValueError("Export exceeds budget")
    raw=output.getvalue().encode("utf-8")
    if len(raw)>2_000_000:raise ValueError("Export exceeds budget")
    return {"content":raw,"next_after":result["next_after"]}
