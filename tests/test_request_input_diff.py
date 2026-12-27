from pyweb.request_input import RequestInput

def test_diff():
    before=RequestInput({"a":1,"b":None,"c":{"x":1}})
    assert before.diff_fields({"a":True,"c":{"x":1},"d":2}) == {
        "added":("d",),"removed":("b",),"modified":("a",)}
    assert before.diff_fields(before)=={"added":(),"removed":(),"modified":()}
