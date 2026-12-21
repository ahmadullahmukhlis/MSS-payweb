from pyweb.queue import Queue

def test_registered():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.registered('email')

def test_registered_names():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.registered_names()==('email','report')

def test_context_names():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.context_names()==('report',)

def test_plain_names():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.plain_names()==('email',)

def test_register_if_missing():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.register_if_missing('new',lambda p:None) and queue.registered('new')

def test_missing_handlers():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.missing_handlers(['email','other'])==('other',)

def test_unregister_many():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    assert queue.unregister_many(['email','other'])==('email',)

def test_job_exists():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    queue.status=lambda id: {'id':id,'state':'pending','attempts':0}
    assert queue.job_exists(1)

def test_job_state():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    queue.status=lambda id: {'id':id,'state':'pending','attempts':0}
    assert queue.job_state(1)=='pending'

def test_job_attempts():
    queue=Queue(None)
    queue.register('email',lambda value:None)
    queue.register('report',lambda value,context:None,with_context=True)
    queue.status=lambda id: {'id':id,'state':'pending','attempts':0}
    assert queue.job_attempts(1)==0
