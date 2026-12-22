from pyweb.middleware_registry import *

def test_feature_1():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert P['required']==('auth',)

def test_feature_2():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_report(R,['web'],P)['ready']

def test_feature_3():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_require(R,['web'],P)==('auth','log')

def test_feature_4():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_compose(R,app,['web'],P) is app

def test_feature_5():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_group_report(R,{'web':P})['web']['ready']

def test_feature_6():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_group_require(R,{'web':P})['web']['ready']

def test_feature_7():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_replace(R,'web',['auth','log'],P) is R

def test_feature_8():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_missing(R,['log'],P)==('auth',)

def test_feature_9():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_diff(R,['web'],['log'])['removed']==('auth',)

def test_feature_10():
    app=lambda *_:None
    R=MiddlewareRegistry().register('auth',lambda a:a).register('log',lambda a:a).group('web',['auth','log'])
    P=middleware_order_policy(required=['auth'],before=[['auth','log']])
    assert middleware_order_gate(R,{'web':P})()
