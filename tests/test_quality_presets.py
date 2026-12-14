import tomllib
import pytest
from pyweb.quality_presets import install_preset, render_preset

def test_preset_is_valid_toml_and_non_overwriting(tmp_path):
    (tmp_path/'pyproject.toml').write_text('[project]\nname="demo"\n')
    result=install_preset(tmp_path,'strict',line_length=88)
    data=tomllib.loads(result.read_text())
    assert data['line-length']==88
    assert 'B' in data['lint']['select']
    with pytest.raises(FileExistsError):
        install_preset(tmp_path,'standard')
    with pytest.raises(ValueError):
        render_preset('unknown')

def test_existing_configuration_not_shadowed(tmp_path):
    (tmp_path/'pyproject.toml').write_text('[tool.ruff]\nline-length=90\n')
    with pytest.raises(FileExistsError):
        install_preset(tmp_path,'standard')
