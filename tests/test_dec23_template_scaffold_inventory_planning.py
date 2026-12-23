import pytest
from pyweb import template_loader as t

def test_scaffold_planning(tmp_path,monkeypatch):
    root=tmp_path/"templates";group=root/"application";kind=group/"demo"
    (kind/"src").mkdir(parents=True)
    (kind/"src/main.py.tmpl").write_text("print(1)")
    (kind/"dot_env.tmpl").write_text("KEY=value")
    (root/"frontends").mkdir()
    monkeypatch.setattr(t,"_ROOT",root)
    assert t.template_groups()==("application","frontends")
    assert t.template_kinds("application")==("demo",)
    assert t.template_exists("application","demo")
    assert not t.template_exists("application","missing")
    assert t.template_paths("application","demo")==(".env","src/main.py")
    assert t.template_by_extension("application","demo")[".py"]==("src/main.py",)
    assert t.template_select_prefix("application","src","demo")=={"src/main.py":"print(1)"}
    dest=tmp_path/"project";dest.mkdir()
    plan=t.template_destination_plan("application",dest,"demo")
    assert plan[".env"]["bytes"]==9
    assert t.template_require_empty_destinations("application",dest,"demo")==plan
    (dest/"src").write_text("collision")
    assert t.template_destination_conflicts("application",dest,"demo")==("src/main.py",)
    with pytest.raises(ValueError): t.template_require_empty_destinations("application",dest,"demo")
    assert set(t.template_manifest_subset("application",[".env"],"demo"))=={".env"}
