import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_converse_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"converse"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-converse"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_converse",root/"src"/"mss_pyweb_converse"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["telegram_router","agent_reply_handler","slack_router","slack_reply_handler"]
    expected += ["SlackSender","SlackDeliveryError","TelegramSender","TelegramDeliveryError"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["converse",["telegram_router","agent_reply_handler"]],["converse_slack",["slack_router","slack_reply_handler"]],["converse_slack_sender",["SlackSender","SlackDeliveryError"]],["converse_telegram_sender",["TelegramSender","TelegramDeliveryError"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
