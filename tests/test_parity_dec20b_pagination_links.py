from pyweb.pagination_links import navigation_links, numbered_links, paginated_resource

def test_named_paginator():
    url="/items?filter=a&p=2"
    assert navigation_links(url,2,30,10,parameter="p")["next"]=="/items?filter=a&p=3"
    assert numbered_links(url,2,3,parameter="p")[0]["url"]=="/items?filter=a&p=1"
    assert paginated_resource([],30,2,10,url,str,parameter="p")["links"]["prev"]=="/items?filter=a&p=1"
