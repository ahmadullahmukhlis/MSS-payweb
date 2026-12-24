import pytest
from pyweb import mail_template_context as mail

def registry():
    return {"notice":mail.template_definition("Hello {name}","Body {name}",mail.context_schema(required=["name"]))}

def test_checked_hash_is_of_returned_render(monkeypatch):
    templates=registry()
    expected=mail.template_render_manifest(templates,"notice",{"name":"A"})["sha256"]
    original=mail.template_render_named
    calls=[]
    def render(*args):
        calls.append(1)
        return original(*args) if len(calls)==1 else {"subject":"Changed","body":"Changed"}
    monkeypatch.setattr(mail,"template_render_named",render)
    assert mail.template_render_checked(templates,"notice",{"name":"A"},expected_sha256=expected)=={"subject":"Hello A","body":"Body A"}
    assert len(calls)==1

def test_authorization_cannot_change_render_snapshot():
    templates=registry();values={"name":"A"}
    def policy(actor,name):
        values["name"]="Changed"
        templates["notice"]["body"]="Changed {name}"
        return True
    assert mail.template_render_authorized(templates,"notice",values,actor="admin",authorize=policy)["body"]=="Body A"

def test_batch_snapshot_and_preflight():
    templates=registry();a={"name":"A"};b={"name":"B"}
    def policy(actor,name):
        b["name"]="Changed"
        return True
    result=mail.template_batch_authorized(templates,[("notice",a),("notice",b)],actor="admin",authorize=policy)
    assert [r["subject"] for r in result]==["Hello A","Hello B"]
    with pytest.raises(ValueError):
        mail.template_batch_authorized(templates,[("notice",a),("missing",b)],actor="admin",authorize=lambda *a:pytest.fail("policy called"))

def test_validator_cannot_mutate_returned_context():
    schema=mail.context_schema(required=["items"])
    def validate(items):
        items.append("changed")
        return True
    assert mail.context_checked({"items":["original"]},schema,{"items":validate})=={"items":["original"]}
