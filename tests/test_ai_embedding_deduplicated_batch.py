import pytest
from pyweb.ai_embedding_deduplicated_batch import embed_unique
def provider(rows): return [[len(t),0] for t in rows]
def run(rows,**kw):
    opts=dict(dimension=2);opts.update(kw)
    return embed_unique(provider,rows,**opts)

def test_ordered():
    assert run(['a','bb','a'])==[[1,0],[2,0],[1,0]]

def test_deduplicated():
    seen=[]
    embed_unique(lambda rows:(seen.extend(rows) or [[1] for _ in rows]),['a','a'],dimension=1)
    assert seen==['a']

def test_independent_copies():
    r=run(['a','a']);r[0][0]=9
    assert r[1]==[1,0]

def test_empty():
    assert embed_unique(lambda _:pytest.fail('provider'),[],dimension=1)==[]

def test_blank():
    with pytest.raises(ValueError): run([' '])

def test_byte_budget():
    with pytest.raises(ValueError): run(['é'],max_bytes=1)

def test_count_budget():
    with pytest.raises(ValueError): run(['a','b'],maximum=1)

def test_dimension():
    with pytest.raises(ValueError): run(['a'],dimension=1)

def test_nonfinite():
    with pytest.raises(ValueError): embed_unique(lambda _:[[float('nan')]],['a'],dimension=1)

def test_count_mismatch():
    with pytest.raises(ValueError): embed_unique(lambda _:[],['a'],dimension=1)
