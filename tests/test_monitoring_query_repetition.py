from contextvars import copy_context
from sqlalchemy import create_engine,text
import pytest
from pyweb.monitoring_query_repetition import QueryRepetitionProfiler

def test_repeated_bound_parameters_and_privacy():
    engine=create_engine("sqlite://")
    profiler=QueryRepetitionProfiler(engine,key=b"k"*32)
    with profiler.scope() as profile,engine.connect() as connection:
        for value in ("private-one","private-two"):
            connection.execute(text("SELECT :value"),{"value":value})
        connection.execute(text("SELECT 'secret-literal'"))
    report=profile.report()
    assert report["attempts"]==3 and report["tracked_patterns"]==2
    assert report["repeated"][0]["count"]==2
    assert "secret" not in str(report) and "private" not in str(report)
    assert not report["active"]
    profiler.close()

def test_caps_and_expired_context():
    engine=create_engine("sqlite://")
    profiler=QueryRepetitionProfiler(engine,capacity=1,max_statement_chars=12)
    with profiler.scope() as profile,engine.connect() as c:
        c.execute(text("SELECT 1"))
        c.execute(text("SELECT 2"))
        c.execute(text("SELECT 123456789"))
        c.execute(text("SELECT 1"))
        context=copy_context()
    def later():
        with engine.connect() as c:c.execute(text("SELECT 1"))
    context.run(later)
    report=profile.report()
    assert report["attempts"]==4 and report["untracked_attempts"]==1
    assert report["oversize_attempts"]==1 and report["repeated"][0]["count"]==2
    profiler.close()

def test_nested_scope_and_close():
    engine=create_engine("sqlite://")
    profiler=QueryRepetitionProfiler(engine)
    with engine.connect() as c,profiler.scope() as outer:
        c.execute(text("SELECT 1"))
        with profiler.scope() as inner:
            c.execute(text("SELECT 1"))
        c.execute(text("SELECT 1"))
    assert inner.report()["attempts"]==1
    assert outer.report()["attempts"]==2
    profiler.close();profiler.close()
    with pytest.raises(RuntimeError):
        with profiler.scope():pass
