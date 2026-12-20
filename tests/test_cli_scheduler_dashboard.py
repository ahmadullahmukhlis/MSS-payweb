from io import StringIO
from pyweb.cli_scheduler_dashboard import schedule_inventory, schedule_results, execution_exit_code

def test_inventory():
    stream=StringIO()
    schedule_inventory([{"name":"reports","expression":"0 8 * * *","timezone":"Asia/Kabul","overlap_seconds":60}],stream=stream,color_mode=False)
    output=stream.getvalue()
    assert "reports" in output and "Asia/Kabul" in output and "60 s" in output
    assert "\x1b[" not in output

def test_results_and_exit_code():
    results=[{"name":"report","status":"ran"},{"name":"cleanup","status":"failed"},{"name":"sync","status":"skipped_overlap"},{"name":"mail","status":"skipped_condition"}]
    stream=StringIO()
    schedule_results(results,stream=stream,color_mode=False)
    assert all(value in stream.getvalue() for value in ("Completed","Failed","Skipped (overlap)","Skipped (condition)"))
    assert execution_exit_code(results)==1
    assert execution_exit_code(results[:1])==0

def test_empty_schedule():
    stream=StringIO()
    schedule_inventory([],stream=stream,color_mode=False)
    assert "Total: 0" in stream.getvalue()
    assert execution_exit_code([])==0
