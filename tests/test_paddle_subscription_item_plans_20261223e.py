import pytest
from pyweb import paddle_items as m
from unittest.mock import Mock
@pytest.fixture
def prices():return {'basic':'pri_basic','extra':'pri_extra'}

def test_item_selection(prices):
    assert m.item_selection(prices,[('basic',1)])==(('basic',1),)

def test_item_proration(prices):
    with pytest.raises(ValueError):m.item_proration('unknown')

def test_item_plan(prices):
    assert m.item_plan(prices,[('basic',1)],proration='do_not_bill')['items']==(('basic',1),)

def test_item_provider_payload(prices):
    assert m.item_provider_payload(prices,[('basic',2)],proration='do_not_bill')['items']==[{'price_id':'pri_basic','quantity':2}]

def test_item_plan_digest(prices):
    assert len(m.item_plan_digest(prices,[('basic',1)],proration='do_not_bill'))==64

def test_item_plan_changes(prices):
    assert m.item_plan_changes(prices,[('basic',1)],[('basic',2)])['changed']=={'basic':(1,2)}

def test_item_quantity_budget(prices):
    with pytest.raises(ValueError):m.item_quantity_budget(prices,[('basic',2)],1)

def test_item_preview_plan(prices):
    s=Mock(spec=m.SubscriptionItems);s.prices=prices;s.change_items.return_value={'preview':True};assert m.item_preview_plan(s,1,'c','s',[('basic',1)],proration='do_not_bill')['preview']['preview']

def test_item_confirmed_change(prices):
    s=Mock(spec=m.SubscriptionItems);s.prices=prices
    with pytest.raises(ValueError):m.item_confirmed_change(s,1,'c','s',[('basic',1)],proration='do_not_bill',expected='bad')
    s.change_items.assert_not_called()

def test_item_plan_report(prices):
    assert m.item_plan_report(prices,[('basic',2)],proration='do_not_bill')['quantity']==2
