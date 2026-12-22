from pyweb.config_layer_provenance import *

def test_feature_1():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_policy({'env':['x']})=={'env':frozenset({'x'})}

def test_feature_2():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_violations([('env',{'y':1})],{'env':['x']})=={'env':('y',)}

def test_feature_3():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_resolve(L,P)[0]=={'x':2}

def test_feature_4():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_report(L,P)['ready']

def test_feature_5():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert len(layer_write_add([('base',{'x':1})],'env',{'x':2},P))==2

def test_feature_6():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_replace(L,'env',{'x':3},P)[1][1]=={'x':3}

def test_feature_7():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert len(layer_write_remove(L,'env',P))==1

def test_feature_8():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_change_report(L,L,P)['values']['changed']==()

def test_feature_9():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_authorized(L,P,actor=1,authorize=lambda *_:True)[0]=={'x':2}

def test_feature_10():
    L=[('base',{'x':1}),('env',{'x':2})]
    P={'base':['x'],'env':['x']}
    assert layer_write_gate(lambda:L,P)()
