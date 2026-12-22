from pyweb.cache_generation_tracker import *

def test_feature_1():
    G=GenerationTracker()
    assert generation_dependency_plan(G,['a'])=={'a':0}

def test_feature_2():
    G=GenerationTracker()
    assert generation_require_dependency_current(G,{'a':0})=={'a':0}

def test_feature_3():
    G=GenerationTracker()
    assert len(generation_dependency_key(G,['a'],'x'))==64

def test_feature_4():
    G=GenerationTracker()
    assert generation_dependency_read(G,{'a':0},lambda:7)==7

def test_feature_5():
    G=GenerationTracker()
    assert generation_dependency_advance(GenerationTracker(),{'a':0})=={'a':1}

def test_feature_6():
    G=GenerationTracker()
    assert generation_dependency_diff(G,{'a':0})=={}

def test_feature_7():
    G=GenerationTracker()
    assert generation_dependency_merge([{'a':0},{'b':2}])=={'a':0,'b':2}

def test_feature_8():
    G=GenerationTracker()
    assert generation_dependency_select({'a':0,'b':1},['b'])=={'b':1}

def test_feature_9():
    G=GenerationTracker()
    assert generation_dependency_publish(G,{'a':0},3,lambda p,v:v)==3

def test_feature_10():
    G=GenerationTracker()
    assert generation_dependency_report(G,{'x':{'a':0}})['x']['current']
