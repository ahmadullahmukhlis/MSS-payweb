import pytest
from pyweb.scout_import_run import *
class Importer(ModelImport):
    def __init__(self): self.engine=object()
    def batch(self,principal,*,after,limit):
        if after==0: return {"count":1,"next_after":1,"task":3}
        return {"count":0,"next_after":None,"task":None}
def wait(*args): return True
def test_options():
    assert import_run_options(0,1,1)==(0,1,1)
def test_start():
    assert import_progress_start(4)["next_after"]==4
def test_validate():
    with pytest.raises(ValueError): import_progress_validate({})
def test_advance():
    assert import_progress_advance(import_progress_start(),{"indexed":1,"finished":False,"next_after":1,"task":3})["tasks"]==[3]
def test_wait():
    assert confirmed_import_wait(None,3,wait=lambda *a:None)
    with pytest.raises(RuntimeError): confirmed_import_wait(None,3,wait=lambda *a:False)
def test_run():
    rows=[]
    result=run_import_progress(Importer(),"u",limit=1,wait=wait,persist=lambda v:(rows.append(v) or True))
    assert result["finished"] and len(rows)==2
    with pytest.raises(ImportInterrupted) as err:
        run_import_progress(Importer(),"u",limit=1,wait=wait,persist=lambda v:False)
    assert err.value.progress==import_progress_start()
def test_resume():
    progress=run_import_progress(Importer(),"u",limit=1,max_batches=1,wait=wait)
    assert resume_import_progress(Importer(),"u",progress,limit=1,wait=wait)["finished"]
def test_digest():
    assert len(import_progress_digest(import_progress_start()))==64
def test_verified():
    row=import_progress_start()
    with pytest.raises(ValueError): resume_verified_import(Importer(),"u",row,expected_digest="bad",limit=1,wait=wait)
    assert resume_verified_import(Importer(),"u",row,expected_digest=import_progress_digest(row),limit=1,wait=wait)["finished"]
def test_completed():
    with pytest.raises(RuntimeError): require_import_completed(import_progress_start())
