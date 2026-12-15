from types import SimpleNamespace
from unittest.mock import MagicMock
from sqlalchemy import column
from pyweb.nova_filters import filtered_page
from pyweb.nova_resources import AdminResources

def test_explicit_null_filter():
    service=object.__new__(AdminResources)
    service.db=MagicMock()
    model=SimpleNamespace(label=column("label"))
    service.resources={"records":SimpleNamespace(authorize=lambda *a:True,scope=lambda u:column("id")>0,fields=["label"],model=model,pk=column("id"))}
    session=service.db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[]
    assert filtered_page(service,1,"records",{"label":None},allowed={"label":type(None)})=={"data":[],"next_after":None}
    assert "label IS NULL" in str(session.execute.call_args.args[0])
