class Index:
    def __init__(self): self.rows=[]
    def put(self,*row): self.rows.append(row)

from pyweb.ai_embedding_batches import prepare_records, record_batches, validate_vector, validate_batch, prepare_embeddings, ingest_validated, embedding_dimension, embedding_norm, normalize_embedding, embedding_plan

def test_prepare_records():
    index=Index()
    assert prepare_records([('a','hello')])==(('a','hello'),)


def test_record_batches():
    index=Index()
    assert len(record_batches([('a','a'),('b','b')],batch_size=1))==2


def test_validate_vector():
    index=Index()
    assert validate_vector([1,2],dimension=2)==(1,2)


def test_validate_batch():
    index=Index()
    assert validate_batch([[1],[2]],2)==((1,),(2,))


def test_prepare_embeddings():
    index=Index()
    assert prepare_embeddings(lambda texts:[[1] for _ in texts],[('a','hello')])==(('a',(1,),'hello'),)


def test_ingest_validated():
    index=Index()
    assert ingest_validated(index,lambda texts:[[1] for _ in texts],[('a','hello')])==1 and index.rows==[('a',[1],'hello')]


def test_embedding_dimension():
    index=Index()
    assert embedding_dimension([1,2])==2


def test_embedding_norm():
    index=Index()
    assert embedding_norm([3,4])==5


def test_normalize_embedding():
    index=Index()
    assert normalize_embedding([3,4])==(0.6,0.8)


def test_embedding_plan():
    index=Index()
    assert embedding_plan([('a','hello')])=={'records':1,'batches':1,'characters':5}
