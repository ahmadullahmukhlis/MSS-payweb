
from pyweb.ai_embedding_inventory_digest import embedding_inventory, embedding_record_digests, embedding_inventory_delta, embedding_inventory_subset, embedding_inventory_merge, embedding_inventory_manifest, embedding_verify_manifest, embedding_manifest_json, embedding_manifest_changes, embedding_manifest_require_no_removals

def test_embedding_inventory():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_inventory(rows,dimension=2)['a']==rows[0]


def test_embedding_record_digests():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert len(embedding_record_digests(rows,dimension=2)['a'])==64


def test_embedding_inventory_delta():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_inventory_delta([],rows,dimension=2)['added']==('a',)


def test_embedding_inventory_subset():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_inventory_subset(rows,['a'],dimension=2)==tuple(rows)


def test_embedding_inventory_merge():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_inventory_merge(rows,[],dimension=2)==tuple(rows)


def test_embedding_inventory_manifest():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_inventory_manifest(rows,dimension=2)['inventory']['count']==1


def test_embedding_verify_manifest():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_verify_manifest(rows,embedding_inventory_manifest(rows,dimension=2),dimension=2)['count']==1


def test_embedding_manifest_json():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert '"count":1' in embedding_manifest_json(rows,dimension=2)


def test_embedding_manifest_changes():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_manifest_changes([],rows,dimension=2)['upsert']==('a',)


def test_embedding_manifest_require_no_removals():
    rows=[{'id':'a','text':'hello','vector':[1,2]}]
    assert embedding_manifest_require_no_removals(rows,rows,dimension=2)['unchanged']==('a',)
