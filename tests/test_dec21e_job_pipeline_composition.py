from pyweb.queue_handler_middleware_pipeline import JobPipeline

def test_append():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.append(f)(2)==5

def test_prepend():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.append(f).prepend(lambda x,n:n(x+1))(2)==7

def test_without():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.append(f).without(f)(2)==3

def test_with_handler():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.with_handler(lambda x:x*3)(2)==6

def test_strict():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.strict().single_use

def test_when():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.when(False,f)(2)==3

def test_count():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.append(f).count()==1

def test_tap():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.tap(lambda x:None)(2)==3

def test_recover():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.with_handler(lambda x:1/0).recover((ZeroDivisionError,),lambda e:0)(2)==0

def test_run_many():
    p=JobPipeline(lambda x:x+1,single_use=True)
    f=lambda x,n:n(x*2)
    assert p.run_many([1,2])==(2,3)
