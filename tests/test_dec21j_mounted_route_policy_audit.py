from fastapi import FastAPI

from pyweb.security_route_method_audit import mounted_method_pairs, mounted_method_inventory, mounted_duplicate_methods, mounted_exact_diff, mounted_policy_report, require_mounted_policy, mounted_methods_for, mounted_write_pairs, mounted_method_changes, mounted_method_counts

def test_mounted_method_pairs():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_method_pairs(app)==(('/api/items','POST'),)


def test_mounted_method_inventory():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_method_inventory(app)=={'/api/items':('POST',)}


def test_mounted_duplicate_methods():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_duplicate_methods(app)==()


def test_mounted_exact_diff():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_exact_diff(app,{'/api/items':['POST']})=={'missing':(), 'unexpected':()}


def test_mounted_policy_report():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_policy_report(app,{})['unexpected']==(('/api/items','POST'),)


def test_require_mounted_policy():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert require_mounted_policy(app,{'/api/items':['POST']})['duplicates']==()


def test_mounted_methods_for():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_methods_for(app,'/api/items')==('POST',)


def test_mounted_write_pairs():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_write_pairs(app)==(('/api/items','POST'),)


def test_mounted_method_changes():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_method_changes(FastAPI(),app)['added']==(('/api/items','POST'),)


def test_mounted_method_counts():
    app=FastAPI();sub=FastAPI()
    sub.add_api_route('/items',lambda:None,methods=['POST']);app.mount('/api',sub)
    assert mounted_method_counts(app)=={'POST':1}
