from pyweb.inertia_pagination_prop_contract import complete_page, page_from_sequence, page_url, page_links, page_with_links, page_identity, page_slice_fields, page_summary, page_merge_adjacent, page_json

from pyweb.inertia_pagination_prop_contract import page_payload

def test_complete_page():
    assert complete_page(page_payload([1],page=1,per_page=1,total=2))


def test_page_from_sequence():
    assert page_from_sequence([1,2,3],page=2,per_page=2)['data']==[3]


def test_page_url():
    assert page_url('/items?sort=name&page=1',2)=='/items?sort=name&page=2'


def test_page_links():
    assert page_links(page_from_sequence([1,2],per_page=1),'/items')[1]['url']=='/items?page=2'


def test_page_with_links():
    assert page_with_links(page_from_sequence([1,2],per_page=1),'/items')['prev_page_url'] is None


def test_page_identity():
    assert page_identity(page_from_sequence([{'id':1}]),'id')==(1,)


def test_page_slice_fields():
    assert page_slice_fields(page_from_sequence([{'id':1,'secret':2}]),['id'])['data']==[{'id':1}]


def test_page_summary():
    assert page_summary(page_from_sequence([1,2],per_page=1))['has_more']


def test_page_merge_adjacent():
    assert page_merge_adjacent(page_from_sequence([1,2],per_page=1),page_from_sequence([1,2],per_page=1,page=2))==[1,2]


def test_page_json():
    assert '"total":1' in page_json(page_from_sequence([1]))
