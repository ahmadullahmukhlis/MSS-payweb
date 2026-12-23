from pyweb.ai_embedding_deduplicated_batch import *
import pytest
def provider(texts): return [[float(len(t)),1.0] for t in texts]

def test_embedding_batch_plan():
    assert embedding_batch_plan(["a","b","a"])["indices"]==(0,1,0)

def test_embedding_vector():
    assert embedding_vector([1,2],2)==(1.0,2.0)

def test_embedding_restore():
    assert embedding_restore([[1,2]],[0,0],dimension=2)==[[1,2],[1,2]]

def test_embedding_batch_report():
    assert embedding_batch_report(["a","a"])["duplicates"]==1

def test_embedding_l2_normalize():
    assert embedding_l2_normalize([3,4],2)==[.6,.8]

def test_embed_normalized():
    assert embed_normalized(provider,["a"],dimension=2)[0][0]>0.7

def test_embed_keyed():
    assert embed_keyed(provider,{"id":"aa"},dimension=2)=={"id":[2,1]}

def test_embed_authorized():
    assert embed_authorized(provider,{"id":"a"},dimension=2,actor="u",authorize=lambda *a:True)["id"]==[1,1]

def test_embedding_require_unit():
    assert embedding_require_unit([1,0],2)==(1,0)

def test_embedding_batch_centroid():
    assert embedding_batch_centroid([[1,2],[3,4]],dimension=2)==[2,3]
