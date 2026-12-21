from pyweb.event_consumer_checkpoint import ConsumerCheckpoint
from pyweb.event_consumer_checkpoint import checkpoint_inventory, checkpoint_lag_report, checkpoint_low_watermark, checkpoint_high_watermark, checkpoint_pending, consume_checkpointed, checkpoint_plan, checkpoint_documents, checkpoint_from_documents, checkpoint_merge_fleet

def test_checkpoint_inventory():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_inventory([c])=={'worker':c}


def test_checkpoint_lag_report():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_lag_report([c],4)=={'worker':4}


def test_checkpoint_low_watermark():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_low_watermark([c])==0


def test_checkpoint_high_watermark():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_high_watermark([c])==0


def test_checkpoint_pending():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_pending(c,[(1,'x')])==((1,'x'),)


def test_consume_checkpointed():
    c=ConsumerCheckpoint('worker')
    assert consume_checkpointed(c,[(1,'x')],lambda v:None,lambda v:None).offset==1


def test_checkpoint_plan():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_plan(c,[(1,'x')])['through']==1


def test_checkpoint_documents():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_documents([c])==({'consumer':'worker','offset':0},)


def test_checkpoint_from_documents():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_from_documents(checkpoint_documents([c]))=={'worker':c}


def test_checkpoint_merge_fleet():
    c=ConsumerCheckpoint('worker')
    assert checkpoint_merge_fleet([c],[c.advance(2)])['worker'].offset==2
