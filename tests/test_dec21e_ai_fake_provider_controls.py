from pyweb.ai_testing import FakeProvider

def test_queue_completion():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.queue_completion('next').pending_completions()==2

def test_queue_embedding():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.queue_embedding([2,3]).pending_embeddings()==2

def test_pending_completions():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.pending_completions()==1

def test_pending_embeddings():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.pending_embeddings()==1

def test_assert_embedding():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert (f.embed('sample')==[1,2]) and f.assert_embedding(0,'sample') is None

def test_assert_completion_count():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.assert_completion_count(0) is None

def test_assert_embedding_count():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.assert_embedding_count(0) is None

def test_snapshot():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.snapshot()=={'completions':[],'embeddings':[]}

def test_reset_calls():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.reset_calls() is None

def test_assert_no_calls():
    f=FakeProvider(completions=['hello'],embeddings=[[1,2]])
    assert f.assert_no_calls() is None
