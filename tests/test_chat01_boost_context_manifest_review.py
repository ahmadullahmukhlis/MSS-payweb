from pyweb.boost import ProjectContext,context_manifest,context_manifest_diff
import pytest
def test_manifest(tmp_path):
    (tmp_path/"docs").mkdir()
    path=tmp_path/"docs"/"guide.md"
    path.write_text("first")
    ctx=ProjectContext(tmp_path,documents=["docs/guide.md"])
    before=context_manifest(ctx)
    assert before["documentation"]["docs/guide.md"]["bytes"]==5
    assert "first" not in str(before)
    path.write_text("second")
    after=context_manifest(ctx)
    diff=context_manifest_diff(before,after)
    assert diff["documentation"]["changed"]==("docs/guide.md",)
    assert diff["packages"]["changed"]==()
    assert context_manifest_diff(after,after)["documentation"]["unchanged"]==("docs/guide.md",)
    with pytest.raises(ValueError):context_manifest_diff({},after)
