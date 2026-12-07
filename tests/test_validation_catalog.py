import pytest
from pyweb.validation import Validator,ValidationError

@pytest.mark.parametrize('rule,valid,invalid',[
    ("accepted",True,False),
    ("declined",False,True),
    ("ascii",'abc','é'),
    ("alpha",'abc','a1'),
    ("alpha_num",'a1','a!'),
    ("alpha_dash",'a-b_1','a b'),
    ("lowercase",'abc','Abc'),
    ("uppercase",'ABC','Abc'),
    ("hex_color",'#abc','#ab'),
    ("uuid",'550e8400-e29b-41d4-a716-446655440000','bad'),
    ("ulid",'01ARZ3NDEKTSV4RRFFQ69G5FAV','bad'),
    ("ip",'192.0.2.1','999.1.1.1'),
    ("ipv4",'192.0.2.1','::1'),
    ("ipv6",'::1','192.0.2.1'),
    ("json",'{"a":1}','{bad}'),
    ("date",'2026-01-01','2026-02-30'),
    ("url",'https://example.org/a','javascript:alert(1)'),
    ("list",[],{}),
    ("distinct",[1,2],[1,1]),
    ("filled",'x',' '),
    ("starts_with:ab,xy",'abc','zzz'),
    ("ends_with:bc,xy",'abc','zzz'),
    ("doesnt_start_with:ab,xy",'zzz','abc'),
    ("doesnt_end_with:bc,xy",'zzz','abc'),
    ("not_in:a,b",'z','a'),
    ("different:other",'x','same'),
    ("confirmed:other",'same','x'),
    ("digits:3",'123','12'),
    ("min_digits:2",'123','1'),
    ("max_digits:2",'12','123'),
    ("digits_between:2,3",'12','1234'),
    ("size:3",'abc','ab'),
    ("between:2,3",'abc','abcd'),
    ("multiple_of:3",6,5),
    ("gt:limit",6,4),
    ("gte:limit",5,4),
    ("lt:limit",4,6),
    ("lte:limit",5,6),
    ("before:2026-01-01",'2025-01-01','2027-01-01'),
    ("after:2026-01-01",'2027-01-01','2025-01-01'),
])
def test_rule(rule,valid,invalid):
    validator=Validator({'value':[rule]})
    assert validator.validate({'value':valid,'other':'same','limit':5})['value']==valid
    with pytest.raises(ValidationError):validator.validate({'value':invalid,'other':'same','limit':5})

@pytest.mark.parametrize('rule',['digits:-1','between:3,2','multiple_of:0','before:bad','starts_with:a,','uuid:x'])
def test_invalid_rule_configuration(rule):
    with pytest.raises(ValueError):Validator({'value':[rule]})
