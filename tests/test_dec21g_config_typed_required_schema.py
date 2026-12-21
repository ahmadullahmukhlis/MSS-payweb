from pyweb.config_required_keys import validate_schema, typed_config, config_with_defaults, config_missing, config_unknown, config_check, config_optional, config_namespace, typed_namespace, config_schema_report

def test_validate_schema():
    assert validate_schema({'port':int})=={'port':int}


def test_typed_config():
    assert typed_config({'port':'80'},{'port':int})=={'port':80}


def test_config_with_defaults():
    assert config_with_defaults({}, {'port':'80'},{'port':int})=={'port':80}


def test_config_missing():
    assert config_missing({'a':' '},['a','b'])==('a','b')


def test_config_unknown():
    assert config_unknown({'a':1,'b':2},{'a':int})==('b',)


def test_config_check():
    assert config_check({'a':'x'},{'a':int,'b':int})=={'a':'invalid','b':'missing'}


def test_config_optional():
    assert config_optional({'a':'2'},{'a':int,'b':int})=={'a':2}


def test_config_namespace():
    assert config_namespace({'APP_PORT':'80','OTHER':'x'},'APP_')=={'PORT':'80'}


def test_typed_namespace():
    assert typed_namespace({'APP_PORT':'80'},'APP_',{'PORT':int})=={'PORT':80}


def test_config_schema_report():
    assert config_schema_report({'a':'1'},{'a':int})=={'valid':True,'errors':{},'unknown':()}
