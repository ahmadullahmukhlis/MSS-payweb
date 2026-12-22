from pyweb import broadcast_batch_channel_admission as m
import asyncio,pytest
from unittest.mock import patch
def run(v):return asyncio.run(v)

def test_subscription_checkpoint():
    assert m.subscription_checkpoint(['a'])['channels']==('a',)

def test_subscription_checkpoint_restore():
    assert m.subscription_checkpoint_restore(m.subscription_checkpoint(['a']))==('a',)

def test_subscription_plan_from_checkpoints():
    assert _plan()['join']==('b',)

def test_subscription_async_call():
    assert run(m.subscription_async_call(lambda:3))==3

def test_subscription_apply_async():
    assert run(_apply())==('b',)

def test_subscription_apply_checkpoint_async():
    assert run(_apply(True))['channels']==('b',)

def test_subscription_reconcile_async():
    assert run(_reconcile())==('a',)

def test_subscription_transition_budget():
    assert m.subscription_transition_budget({'join':('a',),'leave':(),'keep':()},maximum_changes=1)['join']==('a',)

def test_subscription_async_report():
    assert run(_apply('report'))['changes']['join']==('b',)

def test_subscription_require_checkpoint():
    assert m.subscription_require_checkpoint(['a'],m.subscription_checkpoint(['a']))==('a',)

def _plan():
    with patch.object(m,'subscription_plan',return_value={'join':('b',),'leave':('a',),'keep':()}):
        return m.subscription_plan_from_checkpoints(None,1,m.subscription_checkpoint(['a']),m.subscription_checkpoint(['b']))
async def _apply(mode=False):
    with patch.object(m,'subscription_plan',return_value={'join':('b',),'leave':('a',),'keep':()}):
        if mode=='report':return await m.subscription_async_report(lambda *v:True,1,['a'],['b'],lambda v:None,lambda v:None)
        if mode:return await m.subscription_apply_checkpoint_async(lambda *v:True,1,m.subscription_checkpoint(['a']),m.subscription_checkpoint(['b']),lambda v:None,lambda v:None)
        return await m.subscription_apply_async(lambda *v:True,1,['a'],['b'],lambda v:None,lambda v:None)
async def _reconcile():
    with patch.object(m,'authorized_channel_filter',return_value=('a',)):
        return await m.subscription_reconcile_async(None,1,['a','b'],lambda v:None)
