import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_import import ModelImport
from pyweb.scout_import_run import import_progress_start,ImportInterrupted
from pyweb.scout_signed_import_progress import SignedImportProgress


class Row(Model):
    __tablename__="signed_scout_import_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]


@pytest.fixture
def setup():
    db=Database("sqlite://")
    Row.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Row(id=i,owner=1,title="Tea") for i in range(1,4)])
        s.add(Row(id=4,owner=2,title="Other"))
    index=CollectionEngine("rows",fields=["id","title"],searchable=["title"])
    importer=ModelImport(db,index,Row,lambda owner:Row.owner==owner,
                         lambda row:{"id":str(row.id),"title":row.title})
    yield SignedImportProgress(b"x"*32),importer
    db.engine.dispose()


def test_roundtrip(setup):
    service,importer=setup
    row=import_progress_start()
    assert service.verify(importer,"owner:1",service.issue(importer,"owner:1",row))==row


def test_scope_mismatch(setup):
    service,importer=setup
    token=service.issue(importer,"owner:1",import_progress_start())
    with pytest.raises(ValueError):service.verify(importer,"owner:2",token)


def test_index_mismatch(setup):
    service,importer=setup
    token=service.issue(importer,"owner:1",import_progress_start())
    importer.engine.index="other"
    with pytest.raises(ValueError):service.verify(importer,"owner:1",token)


def test_tampered_and_wrong_purpose(setup):
    service,importer=setup
    token=service.issue(importer,"owner:1",import_progress_start())
    wrong=token[:-1]+("0" if token[-1]!="0" else "1")
    with pytest.raises(ValueError):service.verify(importer,"owner:1",wrong)
    with pytest.raises(ValueError):
        service.verify(importer,"owner:1",service.signer.sign_for("other",{}))


def test_ttl_and_scope_validation(setup):
    service,importer=setup
    with pytest.raises(ValueError):SignedImportProgress(b"x"*32,ttl=True)
    with pytest.raises(ValueError):service.issue(importer,"a\x00",import_progress_start())


def test_authorization_before_import(setup):
    service,importer=setup
    with pytest.raises(PermissionError):
        service.run(importer,1,scope="owner:1",authorize=lambda *a:1)
    assert importer.engine.statistics()["documents"]==0


def test_resume_and_persist_signed_tokens(setup):
    service,importer=setup
    tokens=[]
    options={"scope":"owner:1","authorize":lambda *a:True,
             "persist":lambda token:tokens.append(token) or True}
    first=service.run(importer,1,limit=1,max_batches=1,**options)
    assert not first["progress"]["finished"]
    assert service.verify(importer,"owner:1",tokens[0])==first["progress"]
    last=service.run(importer,1,token=first["token"],limit=1,**options)
    assert last["progress"]["finished"] and last["progress"]["indexed"]==3
    assert importer.engine.statistics()["documents"]==3
    with pytest.raises(ValueError):
        service.run(importer,1,token=last["token"],**options)


def test_strict_acknowledgement(setup):
    service,importer=setup
    with pytest.raises(ImportInterrupted) as error:
        service.run(importer,1,scope="owner:1",authorize=lambda *a:True,wait=lambda *a:None)
    assert service.verify(importer,"owner:1",error.value.token)==import_progress_start()


def test_persistence_failure_preserves_previous_checkpoint(setup):
    service,importer=setup
    with pytest.raises(ImportInterrupted) as error:
        service.run(importer,1,scope="owner:1",authorize=lambda *a:True,persist=lambda token:False)
    assert error.value.progress["indexed"]==0
    assert service.verify(importer,"owner:1",error.value.token)["next_after"]==0


def test_resume_reauthorizes(setup):
    service,importer=setup
    first=service.run(importer,1,scope="owner:1",authorize=lambda *a:True,limit=1,max_batches=1)
    with pytest.raises(PermissionError):
        service.run(importer,1,scope="owner:1",authorize=lambda *a:False,token=first["token"])
