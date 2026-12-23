from pyweb.pennant_matrix import *
M={"a":{"beta":True,"new":False},"b":{"beta":False,"new":True}}

def test_matrix_boolean_values():
    assert matrix_boolean_values(M)==M

def test_matrix_enabled_subjects():
    assert matrix_enabled_subjects(M,"beta")==("a",)

def test_matrix_disabled_subjects():
    assert matrix_disabled_subjects(M,"beta")==("b",)

def test_matrix_subject_features():
    assert matrix_subject_features(M,"a")==("beta",)

def test_matrix_feature_ratios():
    assert matrix_feature_ratios(M)=={"beta":.5,"new":.5}

def test_matrix_select():
    assert matrix_select(M,["a"],["beta"])=={"a":{"beta":True}}

def test_matrix_changes():
    assert matrix_changes(M,{"a":{"beta":False,"new":False},"b":M["b"]})==(("a","beta",True,False),)

def test_matrix_require_enabled():
    assert matrix_require_enabled(M,"a",["beta"])==("beta",)

def test_matrix_reason_counts():
    assert matrix_reason_counts({"a":{"x":{"enabled":True,"reason":"rollout"}}})=={"x":{"rollout":1}}

def test_matrix_release_gate():
    assert matrix_release_gate(M,{"beta":.6})["failed"]==("beta",)
