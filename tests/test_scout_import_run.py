import pytest
from sqlalchemy import Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb.scout_import import ModelImport,wait_task
from pyweb.scout_import_run import run_import

class ImportRunRecord(Model):
    __tablename__="test_scout_import_run_records"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    owner:Mapped[int]=mapped_column(Integer)
    title:Mapped[str]=mapped_column(String(100))

def test_bounded_confirmed_import_and_resume():
    database=Database("sqlite://")
    ImportRunRecord.__table__.create(database.engine)
    try:
        with database.transaction() as session:
            session.add_all([ImportRunRecord(id=i,owner=1 if i<4 else 2,title="record") for i in range(1,5)])
        engine=CollectionEngine("import_run",fields=["id","title"],searchable=["title"])
        importer=ModelImport(database,engine,ImportRunRecord,
            lambda principal:ImportRunRecord.owner==principal,
            lambda row:{"id":str(row.id),"title":row.title})
        confirmed=[]
        def wait(provider,task):
            assert wait_task(provider,task) is True
            confirmed.append(task)
            return True
        first=run_import(importer,1,limit=1,max_batches=2,wait=wait)
        assert first=={"indexed":2,"finished":False,"next_after":2,"tasks":[1,2]}
        assert engine.statistics()["documents"]==2
        assert run_import(importer,1,after=first["next_after"],limit=1,wait=wait)=={
            "indexed":1,"finished":True,"next_after":None,"tasks":[3]}
        assert confirmed==[1,2,3]
        assert [row["id"] for row in engine.search("record")]==["1","2","3"]
        with pytest.raises(ValueError):run_import(importer,1,max_batches=0)
        with pytest.raises(RuntimeError,match="Import acknowledgement missing"):
            run_import(importer,1,limit=1,wait=lambda *args:False)
    finally:
        database.dispose()

def test_import_rejects_short_nonterminal_batch_before_wait():
    class Importer(ModelImport):
        def __init__(self):self.engine=object()
        def batch(self,principal,*,after,limit):
            return {"count":1,"task":1,"next_after":1}
    with pytest.raises(ValueError,match="Invalid checkpoint cursor"):
        run_import(Importer(),1,limit=2,wait=lambda *args:pytest.fail("Invalid checkpoint acknowledged"))
