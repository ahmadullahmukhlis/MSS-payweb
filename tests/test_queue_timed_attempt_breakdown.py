from pyweb.queue_job_state_transitions import timed_attempt_report

def test_attempt_breakdown():
    rows=[{"state":state,"at":at} for state,at in [("pending",0),("running",2),("failed",5),("pending",8),("running",10)]]
    result=timed_attempt_report(rows,14)
    assert result["attempts"]==(
        {"attempt":1,"started":2,"ended":5,"seconds":3,"outcome":"failed"},
        {"attempt":2,"started":10,"ended":None,"seconds":4,"outcome":"running"})
    assert result["running_seconds"]==7 and result["pending_seconds"]==4
