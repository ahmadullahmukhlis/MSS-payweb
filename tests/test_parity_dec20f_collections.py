from pyweb.collections import Collection

def test_partition_by():
    yes,no=Collection([1,2,3,4]).partition_by(lambda n:n%2==0)
    assert yes.all()==[2,4]
    assert no.all()==[1,3]
