class Fake:
    def request(self,*a,**k):
        return type('Response',(),{'status_code':401,'headers':{'cache-control':'no-store'}})()

from pyweb.security_authorization_regression_matrix import access_case, guest_cases, principal_cases, ownership_cases, method_cases, matrix_merge, matrix_status_counts, matrix_coverage, assert_matrix_no_store, matrix_report

def test_access_case():
    assert access_case('GET','/private',401)['status']==401


def test_guest_cases():
    assert guest_cases([('GET','/a')])[0]['status']==401


def test_principal_cases():
    assert principal_cases([('GET','/a')],{'x-test':'1'})[0]['headers']=={'x-test':'1'}


def test_ownership_cases():
    assert ownership_cases('GET','/items/1','/items/2',{'x-test':'1'})[1]['status']==403


def test_method_cases():
    assert len(method_cases('/a',['PUT','DELETE']))==2


def test_matrix_merge():
    assert len(matrix_merge(guest_cases([('GET','/a')]),guest_cases([('GET','/b')])))==2


def test_matrix_status_counts():
    assert matrix_status_counts(guest_cases([('GET','/a')]))=={401:1}


def test_matrix_coverage():
    assert matrix_coverage(guest_cases([('GET','/a')]),[('GET','/b')])['missing']==(('GET','/b'),)


def test_assert_matrix_no_store():
    assert assert_matrix_no_store(Fake(),guest_cases([('GET','/a')]))==[401]


def test_matrix_report():
    assert matrix_report(Fake(),guest_cases([('GET','/a')]))['count']==1
