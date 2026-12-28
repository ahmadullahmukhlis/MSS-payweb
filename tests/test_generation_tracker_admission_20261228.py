import pytest
from pyweb.database import Database
from pyweb import cache_generation_tracker as m

def test_namespace_controls():
    with pytest.raises(ValueError):m.GenerationTracker().advance("a\nb")

def test_memory_overflow_atomic_batch():
    g=m.GenerationTracker.from_checkpoint({"generations":{"a":2**63-1,"b":2}})
    with pytest.raises(OverflowError):g.advance_many(["b","a"])
    assert g.current("b")==2 and g.current("a")==2**63-1
    with pytest.raises(ValueError):g.advance_to("c",2**63)

def test_dependency_callback_cannot_replace_checked_plan():
    g=m.GenerationTracker();plan={"a":0}
    def load():
        g.advance("a")
        plan["a"]=1
        return 2
    with pytest.raises(RuntimeError):m.generation_dependency_read(g,plan,load)

def test_dependency_key_bounds():
    with pytest.raises(ValueError):m.generation_dependency_key(m.GenerationTracker(),["a"],"x"*1025)

def test_sql_batch_and_guarded_read():
    db=Database("sqlite://")
    m.CacheGenerationRow.__table__.create(db.engine)
    try:
        g=m.SQLGenerationTracker(db)
        assert g.advance_many(["b","a"])=={"b":1,"a":1}
        assert g.matches_many({"a":1,"b":1})
        assert m.generation_dependency_read(g,{"a":1},lambda:7)==7
        with pytest.raises(RuntimeError):m.generation_dependency_read(g,{"a":0},lambda:7)
    finally:db.engine.dispose()
