import pytest
from pyweb.mail_localized_bundle import MailBundle,MailBundleCatalog
from pyweb.notification_template_context_contract import ContextField
from pyweb.mail_multipart_composer import mail_body_parts

def catalog(**options):
    return MailBundleCatalog({("welcome","en"):MailBundle("Hello {name}","Welcome {name}","<p>{name}</p>"),
        ("welcome","ps"):MailBundle("سلام {name}","ښه راغلاست {name}")},
        {"welcome":{"name":ContextField()}},**options)

def test_single_locale():
    row=catalog().render("welcome",{"name":"A"},preferences=["ps-AF"])
    assert row["locale"]=="ps" and row["subject"]=="سلام A" and row["html"] is None
def test_fallback():
    assert catalog().render("welcome",{"name":"A"},preferences=["fr"])["locale"]=="en"
def test_exact_locale():
    with pytest.raises(KeyError):catalog().render("welcome",{"name":"A"},exact_locale="fr")
def test_html_escape():
    row=catalog().render("welcome",{"name":"<b>x</b>"})
    assert row["html"]=="<p>&lt;b&gt;x&lt;/b&gt;</p>" and row["text"]=="Welcome <b>x</b>"
def test_subject_injection():
    with pytest.raises(ValueError):catalog().render("welcome",{"name":"A\r\nBcc: x"})
def test_typed_context():
    with pytest.raises(ValueError):catalog().render("welcome",{"name":1})
    with pytest.raises(ValueError):catalog().render("welcome",{"name":"A","other":"B"})
def test_coverage_and_release():
    c=catalog()
    assert c.require_complete(["en","ps"])["ps"]["missing"]==()
    with pytest.raises(ValueError):c.require_complete(["fr"])
    assert c.digest()==catalog().digest()
    assert c.digest()!=catalog(maximum=100).digest()
def test_output_budget():
    with pytest.raises(ValueError):catalog(maximum=10).render("welcome",{"name":"A"})
def test_compose():
    m=catalog().compose("welcome",{"name":"A"},sender="a@example.test",recipients=["b@example.test"])
    assert m["Subject"]=="Hello A"
    assert mail_body_parts(m)["html"].strip()=="<p>A</p>"
def test_batch_preflight():
    c=catalog();entries=[{"name":"welcome","preferences":["en"],"context":{"name":"A"}},
                        {"name":"welcome","preferences":["ps"],"context":{"name":"B"}}]
    assert len(c.render_batch(entries,actor="u",authorize=lambda *a:True))==2
    c.render=lambda *a,**k:pytest.fail("Rendering before complete authorization")
    with pytest.raises(PermissionError):c.render_batch(entries,actor="u",authorize=lambda a,n,l:l=="en")
