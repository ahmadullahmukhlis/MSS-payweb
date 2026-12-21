class S:
    def files(self,directory=None,**options):return ['b','a']
    def metadata(self,name):return {'size':1 if name=='a' else 2}
from pyweb.storage_directory_manifest_pagination import inventory_page

from pyweb.storage_directory_manifest_pagination import inventory_cursor_names, inventory_cursor_pages, inventory_page_checked, inventory_page_authorized, inventory_page_sizes, inventory_name_changes, inventory_size_filter, inventory_group_extensions, inventory_page_json, inventory_page_response

def test_inventory_cursor_names():
    s=S()
    assert inventory_cursor_names(['b','a'],limit=1)=={'names':('a',),'next_cursor':'a'}


def test_inventory_cursor_pages():
    s=S()
    assert len(list(inventory_cursor_pages(['a','b'],limit=1)))==2


def test_inventory_page_checked():
    s=S()
    assert inventory_page_checked(s,limit=1)['entries'][0]['name']=='a'


def test_inventory_page_authorized():
    s=S()
    assert inventory_page_authorized(s,actor=1,authorize=lambda a,k:k=='b')['entries'][0]['name']=='b'


def test_inventory_page_sizes():
    s=S()
    assert inventory_page_sizes(inventory_page_checked(s,limit=1))['has_more']


def test_inventory_name_changes():
    s=S()
    assert inventory_name_changes(s,s)=={'added':(),'removed':()}


def test_inventory_size_filter():
    s=S()
    assert inventory_size_filter(s,minimum=2)==('b',)


def test_inventory_group_extensions():
    s=S()
    assert inventory_group_extensions(s)=={'':('a','b')}


def test_inventory_page_json():
    s=S()
    assert 'next_cursor' in inventory_page_json(s)


def test_inventory_page_response():
    s=S()
    assert inventory_page_response(s,actor=1,authorize=lambda *a:True).status_code==200


def test_existing_inventory_order():
    assert inventory_page(S(),limit=1)["entries"][0]["name"]=="a"
