from pyweb.services import Gate


def test_all_gate_selection_cannot_be_weakened_by_callback():
    gate=Gate()
    abilities=["first","denied"]
    def first(user):
        abilities.pop()
        return True
    gate.define("first",first)
    gate.define("denied",lambda user:False)
    assert gate.allows_all(abilities,object()) is False


def test_any_gate_selection_cannot_gain_an_unselected_ability():
    gate=Gate()
    abilities=["first"]
    def first(user):
        abilities.append("allowed")
        return False
    gate.define("first",first)
    gate.define("allowed",lambda user:True)
    assert gate.allows_any(abilities,object()) is False
