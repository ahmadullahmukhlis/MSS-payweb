from pyweb.ai_embedding_model_collection_contract import EmbeddingContract
import pytest
c=EmbeddingContract('provider','model',2)

def test_vector_norm():
    assert c.vector_norm([3,4])==5

def test_normalize_vector():
    assert c.normalize_vector([3,4])==(0.6,0.8)

def test_cosine_similarity():
    assert c.cosine_similarity([1,0],[0,1])==0

def test_euclidean_distance():
    assert c.euclidean_distance([0,0],[3,4])==5

def test_require_nonzero():
    assert c.require_nonzero([1,0])==(1.0,0.0)

def test_vector_digest():
    assert c.vector_digest([1,2])==c.vector_digest([1.,2.])

def test_unique_vectors():
    assert c.unique_vectors([[1,2],[1,2]])==((1.,2.),)

def test_vector_report():
    assert c.vector_report([0,3])=={'dimensions':2,'norm':3,'nonzero':1}

def test_rank_vectors():
    assert c.rank_vectors([1,0],[[0,1],[1,0]])==((1,1.0),(0,0.0))

def test_contract_changes():
    assert c.contract_changes(c.with_revision('2'))=={'revision':('1','2')}
