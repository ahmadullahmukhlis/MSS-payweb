from types import SimpleNamespace

from pyweb.ai_embedding_input_byte_limit import embedding_vector, embedding_vectors, embed_validated, embed_validated_batch, deduplicate_inputs, embed_deduplicated, input_digest, input_batch_digests, embedding_input_plan, embed_authorized_validated

def test_embedding_vector():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embedding_vector([1.0,2.0],dimension=2)==(1.0,2.0)


def test_embedding_vectors():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embedding_vectors([[1]],dimension=1)==((1,),)


def test_embed_validated():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embed_validated(provider,'a',dimension=2)==(1,2)


def test_embed_validated_batch():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embed_validated_batch(provider,['a','b'],dimension=2)==((1,2),(1,2))


def test_deduplicate_inputs():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert deduplicate_inputs(['a','b','a'])==(('a','b'),(0,1,0))


def test_embed_deduplicated():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embed_deduplicated(provider,['a','a'],dimension=2)==((1,2),(1,2))


def test_input_digest():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert len(input_digest('a'))==64


def test_input_batch_digests():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert input_batch_digests(['a','a'])==(input_digest('a'),input_digest('a'))


def test_embedding_input_plan():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embedding_input_plan(['a','a'])=={'items':2,'unique_items':1,'bytes':2,'unique_bytes':1}


def test_embed_authorized_validated():
    provider=SimpleNamespace(embed=lambda text:[1,2])
    assert embed_authorized_validated(provider,['a'],actor='u',authorize=lambda a,t:True,dimension=2)==((1,2),)
