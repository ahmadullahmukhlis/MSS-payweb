from pyweb.services import Gate
def test_gate_rejects_truthy_nonboolean():
    g=Gate()
    g.define("read",lambda user:1)
    assert not g.allows("read",None)
    g.define("read",lambda user:True)
    assert g.allows("read",None)
