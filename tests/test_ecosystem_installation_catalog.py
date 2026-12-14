from pyweb.ecosystem_cli import main,schemas
from pyweb.personal_tokens import PersonalToken
from pyweb.paddle_subscriptions import PaddleSubscription
from pyweb.paddle_payments import PaddlePayment
def test_catalog_and_reactive_assets(tmp_path):
    assert schemas("personal-tokens")== (PersonalToken,)
    assert {PaddleSubscription,PaddlePayment}<=set(schemas("paddle"))
    assert main(["livewire:install",str(tmp_path)])==0
    assert (tmp_path/"livewire.mjs").is_file()
    assert (tmp_path/"livewire-dom.mjs").is_file()
    assert main(["precognition:install",str(tmp_path)])==0
    assert (tmp_path/"precognition.mjs").is_file()
