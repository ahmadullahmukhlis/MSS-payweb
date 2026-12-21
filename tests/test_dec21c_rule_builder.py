from enum import Enum
from pyweb.rule_builder import Rules
from pyweb.validation import Validator
def passes(rule,value,**context):
    return Validator({'x':[rule]}).passes({'x':value,**context})
def test_predicate(): assert passes(Rules.predicate(lambda v,d:v>1),2)
def test_one_of(): assert passes(Rules.one_of(1,'a'),1) and not passes(Rules.one_of(1),True)
def test_not_one_of(): assert not passes(Rules.not_one_of('a'),'a')
def test_enum():
    class Status(Enum): ACTIVE='active'
    assert passes(Rules.enum(Status),'active')
def test_matches(): assert passes(Rules.matches(r'[a-z]+'),'abc')
def test_all_of(): assert passes(Rules.all_of(Rules.one_of(1,2),Rules.not_one_of(2)),1)
def test_any_of(): assert passes(Rules.any_of(Rules.one_of(1),Rules.one_of(2)),2)
def test_when():
    rule=Rules.when(lambda d:d.get('flag') is True,Rules.one_of(1))
    assert not passes(rule,2,flag=True) and passes(rule,2,flag=False)
def test_each(): assert passes(Rules.each(Rules.one_of(1,2)),[1,2])
def test_mapping_values(): assert passes(Rules.mapping_values(Rules.one_of(1)),{'a':1})
