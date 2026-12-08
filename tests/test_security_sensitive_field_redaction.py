from pyweb.security_sensitive_field_redaction import redact
def test_redact():
    source={"Authorization":"secret","data":[{"password":"hidden","id":3}]}
    assert redact(source)=={"Authorization":"[REDACTED]","data":[{"password":"[REDACTED]","id":3}]}
    assert source["Authorization"]=="secret"
    cyclic={}
    cyclic["self"]=cyclic
    assert redact(cyclic,max_depth=1)=={"self":"[TRUNCATED]"}
