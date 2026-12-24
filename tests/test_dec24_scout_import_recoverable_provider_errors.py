import httpx
import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_run import (
    run_import_progress,ImportInterrupted,import_progress_start,import_progress_validate,
    confirmed_import_wait,resume_import_progress,
)

class Importer(ModelImport):
    def __init__(self):
        self.engine=object()
        self.calls=[]
    def batch(self,principal,*,after,limit):
        self.calls.append(after)
        if after==0:return {"task":1,"count":limit,"next_after":10}
        if len(self.calls)==2:raise httpx.ConnectError("unavailable")
        return {"task":2,"count":1,"next_after":None}

def test_provider_error_preserves_last_checkpoint_and_resume():
    importer=Importer()
    persisted=[]
    with pytest.raises(ImportInterrupted) as exc:
        run_import_progress(importer,1,limit=2,wait=lambda *a:True,
            persist=lambda progress:persisted.append(progress) or True)
    assert exc.value.progress==persisted[-1]
    assert exc.value.progress["next_after"]==10
    assert exc.value.progress["indexed"]==2
    assert isinstance(exc.value.__cause__,httpx.ConnectError)
    result=resume_import_progress(importer,1,exc.value.progress,limit=2,wait=lambda *a:True)
    assert result["finished"] and result["indexed"]==3
    assert importer.calls==[0,10,10]

def test_persistence_oserror_does_not_advance():
    def persist(progress):
        raise OSError("disk full")
    with pytest.raises(ImportInterrupted) as exc:
        run_import_progress(Importer(),1,limit=2,wait=lambda *a:True,persist=persist)
    assert exc.value.progress==import_progress_start()

@pytest.mark.parametrize("changes",[{"indexed":1},{"finished":True,"next_after":None},{"indexed":501,"batches":1},{"tasks":[1],"batches":1}])
def test_impossible_progress_rejected(changes):
    with pytest.raises(ValueError):
        import_progress_validate({**import_progress_start(),**changes})

@pytest.mark.parametrize("value",[False,0,1,"success",{}])
def test_ambiguous_ack_rejected(value):
    with pytest.raises(RuntimeError):
        confirmed_import_wait(None,1,wait=lambda *a:value)

def test_legacy_none_and_explicit_true_ack():
    assert confirmed_import_wait(None,1,wait=lambda *a:None)
    assert confirmed_import_wait(None,1,wait=lambda *a:True)
