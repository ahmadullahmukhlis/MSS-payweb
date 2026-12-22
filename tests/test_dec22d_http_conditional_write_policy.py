from pyweb.http_conditional_write_policy import *

def test_feature_1():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_header_value(H,'if-match')=='"v1"'

def test_feature_2():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_admission('update',H,'"v1"')=='"v1"'

def test_feature_3():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_apply('update',H,lambda:'"v1"',lambda v:{'applied':True})['applied']

def test_feature_4():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_transaction(D,'update',H,lambda s:'"v1"',lambda s,v:{'applied':True})['applied']

def test_feature_5():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_authorized('update',H,lambda:'"v1"',lambda v:{'applied':True},actor=1,authorize=lambda *_:True)['applied']

def test_feature_6():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_result({'applied':True,'etag':'"v2"'})['ETag']=='"v2"'

def test_feature_7():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_response({'applied':True},status=204).status_code==204

def test_feature_8():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_service('update',lambda:'"v1"',lambda v:{'applied':True})(H)['applied']

def test_feature_9():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert callable(conditional_write_dependency('update',lambda r:'"v1"'))

def test_feature_10():
    from starlette.datastructures import Headers
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    H=Headers({'if-match':'"v1"'})
    D=N(transaction=lambda:nullcontext(None))
    assert conditional_write_error(412).status_code==412
