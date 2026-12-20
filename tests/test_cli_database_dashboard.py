from io import StringIO
from sqlalchemy import create_engine
from pyweb.database_health import health_report
from pyweb.cli_database_dashboard import show_database_health

def test_sqlite_report():
    engine=create_engine("sqlite://")
    try:
        stream=StringIO()
        assert show_database_health(health_report(engine),stream=stream,color_mode=False)==0
        output=stream.getvalue()
        assert "Connected" in output and "sqlite" in output
        assert "Connection pool" in output and "Database features" in output
        assert "\x1b[" not in output
    finally:
        engine.dispose()

def test_unavailable_report():
    stream=StringIO()
    report={"dialect":"postgresql","driver":"psycopg","connection":{"ok":False,"elapsed_ms":None},"pool":{"type":"QueuePool"},"features":{}}
    assert show_database_health(report,stream=stream,color_mode=False)==1
    assert "Unavailable" in stream.getvalue()

def test_latency_and_no_secrets():
    stream=StringIO()
    report={"dialect":"sqlite","driver":"pysqlite","connection":{"ok":True,"elapsed_ms":1.234},"pool":{},"features":{"insert_returning":True},"url":"secret-password"}
    assert show_database_health(report,stream=stream,color_mode=False)==0
    assert "1.23 ms" in stream.getvalue()
    assert "secret-password" not in stream.getvalue()
