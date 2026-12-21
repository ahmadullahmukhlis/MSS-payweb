from unittest.mock import patch
import pytest

from pyweb.queue_pending_reschedule import schedule_change, schedule_change_plan, schedule_plan_summary, schedule_plan_delta, schedule_plan_targets, schedule_plan_expected, schedule_plan_reverse, schedule_plan_changed, schedule_plan_apply, schedule_plan_report

def test_schedule_change():
    assert schedule_change(1,2,3)=={'id':1,'expected':2,'available':3}


def test_schedule_change_plan():
    assert len(schedule_change_plan([(1,2,3)]))==1


def test_schedule_plan_summary():
    assert schedule_plan_summary([(1,2,3)])['later']==1


def test_schedule_plan_delta():
    assert schedule_plan_delta([(1,2,3)])==((1,1),)


def test_schedule_plan_targets():
    assert schedule_plan_targets([(1,2,3)])=={1:3}


def test_schedule_plan_expected():
    assert schedule_plan_expected([(1,2,3)])=={1:2}


def test_schedule_plan_reverse():
    assert schedule_plan_reverse([(1,2,3)])==((1,3,2),)


def test_schedule_plan_changed():
    assert schedule_plan_changed([(1,2,2)])==()


def test_schedule_plan_apply():
    with patch('pyweb.queue_pending_reschedule.reschedule',return_value=False):
        assert schedule_plan_apply(None,[(1,2,3)],actor='u',authorize=lambda *a:True,confirmed=True)==({'id':1,'applied':False},)


def test_schedule_plan_report():
    with patch('pyweb.queue_pending_reschedule.reschedule',return_value=False):
        assert schedule_plan_report(None,[(1,2,3)],actor='u',authorize=lambda *a:True,confirmed=True)['skipped']==(1,)
