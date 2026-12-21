from pyweb import deployment_config_file_size_contract as m
import pytest
data={'port':80,'debug':False}

def test_config_key_inventory():
    assert m.config_key_inventory(data)==('debug','port')

def test_config_missing_keys():
    assert m.config_missing_keys(data,['host'])==('host',)

def test_config_extra_keys():
    assert m.config_extra_keys(data,['port'])==('debug',)

def test_config_type_report():
    assert m.config_type_report(data,{'port':str})=={'port':{'expected':'str','actual':'int'}}

def test_config_schema_report():
    assert m.config_schema_report(data,required=['port'])['valid']

def test_config_select():
    assert m.config_select(data,['debug'])=={'debug':False}

def test_config_canonical_bytes():
    assert m.config_canonical_bytes(data)==b'{"debug":false,"port":80}'

def test_config_defaults():
    assert m.config_defaults(data,{'port':90,'host':'localhost'})['port']==80

def test_config_require_predicates():
    assert m.config_require_predicates(data,{'port':lambda x:0<x<65536})==data

def test_config_release_check():
    assert _release()

def _release():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    with TemporaryDirectory() as directory:
        path=Path(directory)/'config.json';path.write_bytes(m.config_canonical_bytes(data))
        return m.config_release_check(path,required=['port'])['digest']==m.config_digest(data)
