from pyweb.log_context import *

def test_feature_1():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert P['required']==('request_id',)

def test_feature_2():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert audit_context_project({'request_id':'r','other':1},P)=={'request_id':'r'}

def test_feature_3():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert audit_context_record('job.done',{'request_id':'r'},P)['event']=='job.done'

def test_feature_4():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert audit_context_emit(logging.getLogger('test.audit'),'done',{'request_id':'r'},P)['event']=='done'

def test_feature_5():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert 'request_id' in audit_context_encode('done',{'request_id':'r'},P)

def test_feature_6():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert len(audit_context_digest('done',{'request_id':'r'},P))==64

def test_feature_7():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert audit_context_bind(current_context,{'request_id':'r'},P)()=={'request_id':'r'}

def test_feature_8():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert run(audit_context_async_bind(current_context,{'request_id':'r'},P)())=={'request_id':'r'}

def test_feature_9():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert len(audit_context_batch([('done',{'request_id':'r'})],P))==1

def test_feature_10():
    import asyncio
    run=asyncio.run
    P=audit_context_schema(['request_id'])
    assert audit_context_report({'other':1},P)['missing']==('request_id',)
