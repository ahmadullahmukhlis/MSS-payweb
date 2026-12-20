import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_checkpoint import import_checkpoint

def test_async_acknowledgement(monkeypatch):
    importer=object.__new__(ModelImport)
    monkeypatch.setattr(ModelImport,"batch",lambda self,principal,**kw:{"task":1,"count":1,"next_after":None})
    importer.engine=object()
    async def wait(engine,task):return True
    with pytest.raises(TypeError):
        import_checkpoint(importer,"principal",wait=wait,require_ack=True)
