
import pytest
from pyweb.ai_testing import FakeProvider

def test_scripts():
    p=FakeProvider().queue_completions(["one","two"]).queue_embeddings([[1,0],[0,1]])
    p.assert_pending(completions=2,embeddings=2)
    messages=[{"role":"system","content":"Answer"},{"role":"user","content":"Hi"}]
    assert p.complete(messages)=="one"
    assert p.embed("text")==[1,0]
    p.assert_completion_roles(0,["system","user"])
    p.assert_completion_contains(0,"Hi",role="user")
    p.assert_completion_sequence([messages])
    p.assert_embedding_sequence(["text"])
    assert p.last_completion()==messages
    assert p.last_embedding()=="text"
    assert p.discard_pending()=={"completions":1,"embeddings":1}
    p.assert_consumed()

def test_batch_preflight():
    p=FakeProvider()
    with pytest.raises(ValueError):
        p.queue_embeddings([[1],[]])
    p.assert_pending(completions=0,embeddings=0)
