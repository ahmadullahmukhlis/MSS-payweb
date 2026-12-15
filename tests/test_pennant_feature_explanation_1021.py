from unittest.mock import MagicMock
from pyweb.pennant import Feature,Features

def test_decisions_preserve_eligibility_precedence():
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[("blocked",True),("assigned",False)]
    f=Features(db,{"blocked":Feature(10000,lambda _:False),"assigned":Feature(10000),"rollout":Feature(10000)})
    expected={"blocked":{"enabled":False,"reason":"ineligible"},"assigned":{"enabled":False,"reason":"assignment"},"rollout":{"enabled":True,"reason":"rollout"}}
    assert f.decisions("user",1)==expected
    assert f.snapshot("user",1)=={k:v["enabled"] for k,v in expected.items()}
