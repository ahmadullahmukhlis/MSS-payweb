from pyweb.horizon_job_page import *
import pytest
ROWS={"jobs":[{"id":1,"name":"job","state":"failed","attempts":2,"available":10,"group_id":None}],"next_after":None}
def iterator_test():
    from unittest.mock import patch
    with patch("pyweb.horizon_job_page.job_page",return_value=ROWS):
        return list(iter_job_pages(None,"u",["job"],lambda *a:True))==[ROWS]
def collector_test():
    from unittest.mock import patch
    with patch("pyweb.horizon_job_page.job_page",return_value=ROWS):
        return collect_job_inventory(None,"u",["job"],lambda *a:True)["complete"]

def test_validate_job_page():
    assert validate_job_page(ROWS)==ROWS

def test_job_page_ids():
    assert job_page_ids(ROWS)==(1,)

def test_job_page_attempts():
    assert job_page_attempts(ROWS)["total"]==2

def test_job_page_by_name():
    assert job_page_by_name(ROWS)=={"job":1}

def test_job_page_group_inventory():
    assert job_page_group_inventory(ROWS)=={}

def test_job_page_json():
    assert '"attempts":2' in job_page_json(ROWS)

def test_job_page_csv():
    assert "1,job,failed,2,10" in job_page_csv(ROWS)

def test_iter_job_pages():
    assert iterator_test()

def test_collect_job_inventory():
    assert collector_test()

def test_job_inventory_summary():
    assert job_inventory_summary({"jobs":ROWS["jobs"],"next_after":None,"complete":True})["states"]=={"failed":1}
