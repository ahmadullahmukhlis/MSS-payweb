import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_socialite_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"socialite"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-socialite"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_socialite",root/"src"/"mss_pyweb_socialite"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["SocialConfig","SocialLogin","SocialAttempt","SocialIdentity","DiscordSocialLogin"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["social",["SocialConfig","SocialLogin","SocialAttempt","SocialIdentity"]],["social_discord",["DiscordSocialLogin"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
