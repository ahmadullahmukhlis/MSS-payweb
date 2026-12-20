from pyweb.validation_dependent_fields import required_when,prohibited_when
def test_rules():
    assert required_when({"mode":"a"},"key","mode","b")
    assert not required_when({"mode":"b"},"key","mode","b")
    assert required_when({"mode":"b","key":0},"key","mode","b")
    assert not required_when({"mode":"b","key":" "},"key","mode","b")
    assert not prohibited_when({"mode":"b","key":None},"key","mode","b")
    assert prohibited_when({"mode":"b"},"key","mode","b")
