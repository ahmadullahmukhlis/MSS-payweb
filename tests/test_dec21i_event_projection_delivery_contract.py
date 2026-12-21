from pyweb.event_payload_projection import projection_schema, project_schema, projection_intersection, projection_union, projection_required_nonnull, projection_public_payload, projection_pipeline, project_event_handler, project_event_routes, project_event_dispatch

def test_projection_schema():
    assert projection_schema(['a'],required=['a'])=={'fields':('a',),'required':('a',)}


def test_project_schema():
    assert project_schema({'a':1,'b':2},projection_schema(['a']))=={'a':1}


def test_projection_intersection():
    assert projection_intersection(projection_schema(['a','b']),projection_schema(['a']))['fields']==('a',)


def test_projection_union():
    assert projection_union(projection_schema(['a']),projection_schema(['b']))['fields']==('a','b')


def test_projection_required_nonnull():
    assert projection_required_nonnull({'a':1},projection_schema(['a'],required=['a']))=={'a':1}


def test_projection_public_payload():
    assert projection_public_payload({'a':1,'secret':'x'},projection_schema(['a']),denied=['secret'])=={'a':1}


def test_projection_pipeline():
    assert projection_pipeline({'a':1,'b':2},projection_schema(['a','b']),projection_schema(['a']))=={'a':1}


def test_project_event_handler():
    assert project_event_handler(lambda v:v['a'],projection_schema(['a']))({'a':1})==1


def test_project_event_routes():
    assert project_event_routes({'a':1},{'public':projection_schema(['a'])})=={'public':{'a':1}}


def test_project_event_dispatch():
    assert project_event_dispatch({'a':1},{'public':projection_schema(['a'])},{'public':lambda v:v},authorize=lambda *a:True)=={'public':{'a':1}}
