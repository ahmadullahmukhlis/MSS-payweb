from pyweb import ai_embedding_input_byte_limit as m
import pytest
rows=['alpha','beta','alpha']

def test_input_batch_sizes():
    assert m.input_batch_sizes(rows)==(5,4,5)

def test_input_batch_remaining():
    assert m.input_batch_remaining(rows,max_total=20)==6

def test_input_duplicate_indices():
    assert m.input_duplicate_indices(rows)==(2,)

def test_input_require_distinct():
    assert m.input_require_distinct(rows[:2])==tuple(rows[:2])

def test_input_batch_groups():
    assert m.input_batch_groups(rows)==((0,2),(1,))

def test_input_batch_partition():
    assert m.input_batch_partition(rows,batch_bytes=9)==(('alpha','beta'),('alpha',))

def test_input_batch_digest():
    assert len(m.input_batch_digest(rows))==64

def test_input_require_digest():
    assert m.input_require_digest(rows,m.input_batch_digest(rows))==m.input_batch_digest(rows)

def test_embedding_batch_dimension_report():
    assert m.embedding_batch_dimension_report([[0,0],[1,2]],dimension=2)['zero_vectors']==(0,)

def test_embed_partitioned():
    assert _embed()==((5,),(4,),(5,))

def _embed():
    class Provider:
        def embed(self,text): return [len(text)]
    return m.embed_partitioned(Provider(),rows,dimension=1,batch_bytes=9)
