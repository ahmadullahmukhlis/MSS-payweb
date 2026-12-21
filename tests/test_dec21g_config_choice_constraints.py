from pyweb.config_choice_list import choice_policy, require_choices, format_choices, choice_defaults, choice_aliases, choice_union, choice_exclusive, choice_dependencies, choice_fields, choice_changes


def test_choice_policy():
    assert choice_policy(['a','b'],required=['a'])==(frozenset({'a','b'}),frozenset({'a'}))


def test_require_choices():
    assert require_choices('a,b',['a','b'],required=['a'])==('a','b')


def test_format_choices():
    assert format_choices(['b','a'],['a','b'])=='b,a'


def test_choice_defaults():
    assert choice_defaults(None,['a'],['a'])==('a',)


def test_choice_aliases():
    assert choice_aliases('old',{'old':'new'},['new'])==('new',)


def test_choice_union():
    assert choice_union('a','b',['a','b'])=='a,b'


def test_choice_exclusive():
    assert choice_exclusive('a',['a','b'],[['a','b']])==('a',)


def test_choice_dependencies():
    assert choice_dependencies('a,b',['a','b'],{'a':['b']})==('a','b')


def test_choice_fields():
    assert choice_fields({'m':'a'},{'m':{'allowed':['a']}})=={'m':('a',)}


def test_choice_changes():
    assert choice_changes('a','b',['a','b'])=={'added':('b',),'removed':('a',)}
