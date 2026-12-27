import pytest
from pyweb.horizon_job_page import validate_job_page
def test_large_id():
    row=dict(id=2**63,name="job",state="failed",attempts=1,available=1,group_id=None)
    with pytest.raises(ValueError):validate_job_page({"jobs":[row],"next_after":None})
