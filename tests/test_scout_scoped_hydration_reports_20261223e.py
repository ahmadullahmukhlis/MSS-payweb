import pytest
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.scout_collection_engine import CollectionEngine
from pyweb import scout_hydration as m

class ScopedHydrationReportRecord(Model):
    __tablename__="test_scoped_hydration_report_records"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    owner:Mapped[int]=mapped_column(Integer)
    title:Mapped[str]=mapped_column(String(120))

@pytest.fixture
def fetch():
    db=Database("sqlite://")
    ScopedHydrationReportRecord.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([
                ScopedHydrationReportRecord(id=1,owner=7,title="first"),
                ScopedHydrationReportRecord(id=2,owner=8,title="private"),
                ScopedHydrationReportRecord(id=3,owner=7,title="last"),
            ])
        engine=CollectionEngine("hydration",fields=["id","title"],searchable=["title"])
        engine.index_documents([{"id":str(i),"title":"x"} for i in (1,2,3)])
        def scope(principal):return ScopedHydrationReportRecord.owner==principal
        def project(record):return {"id":record.id}
        yield (db,engine,ScopedHydrationReportRecord,7,"x"),{"scope":scope,"project":project}
    finally:
        db.dispose()

def test_hydration_page_policy():
    assert m.hydration_page_policy(20,0)=={'limit':20,'offset':0}

def test_hydration_hit_identities():
    assert m.hydration_hit_identities([{'id':'1'},{'id':'2'}])==(1,2)

def test_hydration_projection_order():
    assert m.hydration_projection_order([2,1],{1:'a',2:'b'},str.upper)==['B','A']

def test_hydration_search_page(fetch):
    args,options=fetch
    assert m.hydration_search_page(*args,**options,limit=2)=={
        "data":[{"id":1}],"offset":0,"limit":2,"returned":1,"next_offset":2}

def test_hydration_search_pages(fetch):
    args,options=fetch
    pages=list(m.hydration_search_pages(*args,**options,limit=2,max_pages=2))
    assert len(pages)==2
    assert pages[0]["data"]==[{"id":1}] and pages[0]["next_offset"]==2
    assert pages[1]["data"]==[{"id":3}] and pages[1]["offset"]==2
    assert pages[1]["next_offset"] is None

def test_hydration_collect():
    assert m.hydration_collect([{'data':[1],'limit':2,'offset':0,'next_offset':2}])['data']==[1]

def test_hydration_search_collect(fetch):
    args,options=fetch
    assert m.hydration_search_collect(*args,**options,limit=2,max_pages=2)=={
        "data":[{"id":1},{"id":3}],"pages":2,"next_offset":None}
    assert m.hydration_search_collect(*args,**options,limit=2,max_pages=1)=={
        "data":[{"id":1}],"pages":1,"next_offset":2}

def test_hydration_page_report():
    assert m.hydration_page_report({'data':[1],'limit':2,'offset':0,'next_offset':2})['returned']==1

def test_hydration_first(fetch):
    args,options=fetch
    assert m.hydration_first(*args,**options)=={'id':1}
    assert m.hydration_first(*args,**options,offset=3) is None

def test_hydration_require_results():
    with pytest.raises(LookupError):m.hydration_require_results({'data':[]})

def test_hydration_search_empty_authorized_page_continues(fetch):
    args,options=fetch
    database,engine,model,_,term=args
    with database.transaction() as session:
        session.get(model,1).owner=8
    pages=list(m.hydration_search_pages(*args,**options,limit=2,max_pages=2))
    assert pages[0]["data"]==[] and pages[0]["next_offset"]==2
    assert pages[1]["data"]==[{"id":3}] and pages[1]["next_offset"] is None

def test_hydration_rejects_unscoped_search(fetch):
    args,options=fetch
    with pytest.raises(PermissionError,match="Scope required"):
        m.hydration_search_page(*args,scope=lambda principal:True,project=options["project"])
