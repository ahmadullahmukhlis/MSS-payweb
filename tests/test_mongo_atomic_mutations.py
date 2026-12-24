from copy import deepcopy
from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_atomic_mutations import Mutation,MutationConflict,mutate_documents


class Collection:
    def __init__(self):
        self.rows={"a:one":{"_id":"a:one","tenant":"a","version":0,"title":"old"},
                   "a:two":{"_id":"a:two","tenant":"a","version":0,"title":"second"},
                   "b:one":{"_id":"b:one","tenant":"b","version":0,"title":"other"}}
        self.database=SimpleNamespace(client=self)
        self.transactions=0
    @contextmanager
    def start_session(self):yield self
    def with_transaction(self,callback,**options):
        self.transactions+=1
        snapshot=deepcopy(self.rows)
        try:return callback(self)
        except BaseException:
            self.rows=snapshot
            raise
    def match(self,predicate):
        row=self.rows.get(predicate["_id"])
        return row if row and all(row.get(k)==v for k,v in predicate.items()) else None
    def update_one(self,predicate,update,*,session):
        assert session is self
        row=self.match(predicate)
        if row is not None:
            row.update(update["$set"]);row["version"]+=1
        return SimpleNamespace(matched_count=int(row is not None))
    def replace_one(self,predicate,document,*,session):
        assert session is self
        row=self.match(predicate)
        if row is not None:self.rows[predicate["_id"]]=deepcopy(document)
        return SimpleNamespace(matched_count=int(row is not None))
    def delete_one(self,predicate,*,session):
        assert session is self
        row=self.match(predicate)
        if row is not None:del self.rows[predicate["_id"]]
        return SimpleNamespace(deleted_count=int(row is not None))


def setup():
    collection=Collection()
    return collection,Documents(collection,"a",fields=["title"])


def run(store,rows,**options):
    return mutate_documents(store,rows,**{"actor":"operator","authorize":lambda *a:True,**options})


def test_commit_and_tenant_isolation():
    c,s=setup()
    result=run(s,[Mutation("one",0,"replace",{"title":"new"}),Mutation("two",0,"delete")])
    assert result==({"id":"one","version":1,"operation":"replace"},
                    {"id":"two","version":None,"operation":"delete"})
    assert c.rows["a:one"]["title"]=="new" and "a:two" not in c.rows
    assert c.rows["b:one"]["title"]=="other"


def test_conflict_aborts_all_writes():
    c,s=setup()
    before=deepcopy(c.rows)
    with pytest.raises(MutationConflict):
        run(s,[Mutation("one",0,"update",{"title":"new"}),Mutation("two",1,"delete")])
    assert c.rows==before


def test_preflight_and_budget():
    c,s=setup()
    rows=[Mutation("one",0,"update",{"title":"new"}),Mutation("two",0,"delete")]
    with pytest.raises(PermissionError):
        run(s,rows,authorize=lambda a,t,i,o,f:i=="one")
    with pytest.raises(ValueError):run(s,rows,maximum=1)
    with pytest.raises(ValueError):run(s,rows,max_bytes=1)
    with pytest.raises(ValueError):run(s,[rows[0],rows[0]])
    with pytest.raises(ValueError):run(s,[Mutation("one",0,"update",{"tenant":"b"})])
    assert c.transactions==0
