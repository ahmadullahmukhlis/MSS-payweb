from pyweb.frontend_api_contract_breaking_diff import breaking_changes
def schema(op=None,path_params=None):
    return {"paths":{"/x":{"get":op or {}, "parameters":path_params or []}}}
def p(required=False):return {"in":"query","name":"q","required":required}
def test_required():assert breaking_changes(schema(),schema({"parameters":[p(True)]}))["required_parameters"]==[{"path":"/x","method":"get","in":"query","name":"q"}]
def test_optional():assert breaking_changes(schema(),schema({"parameters":[p()]}))["required_parameters"]==[]
def test_required_transition():assert len(breaking_changes(schema({"parameters":[p()]}),schema({"parameters":[p(True)]}))["required_parameters"])==1
def test_existing():assert breaking_changes(schema({"parameters":[p(True)]}),schema({"parameters":[p(True)]}))["required_parameters"]==[]
def test_path_parameter():assert len(breaking_changes(schema(),schema(path_params=[p(True)]))["required_parameters"])==1
def test_override():assert breaking_changes(schema(),schema({"parameters":[p()]},[p(True)]))["required_parameters"]==[]
def test_response():assert breaking_changes(schema({"responses":{"200":{},"404":{}}}),schema({"responses":{"200":{}}}))["removed_responses"]==[{"path":"/x","method":"get","status":"404"}]
def test_body():assert breaking_changes(schema(),schema({"requestBody":{"required":True}}))["required_bodies"]==[{"path":"/x","method":"get"}]
def test_ref_skipped():assert breaking_changes(schema(),schema({"parameters":[{"$ref":"#/components/parameters/X"}]}))["required_parameters"]==[]
def test_removed():assert breaking_changes(schema(),{"paths":{}})["removed"]==[{"path":"/x","method":"get"}]
