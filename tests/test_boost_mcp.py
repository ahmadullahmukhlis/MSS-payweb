from fastapi import FastAPI
from pyweb.boost import ProjectContext
from pyweb.boost_mcp import context_tools
def test_tools_limit_project_context(tmp_path):
    (tmp_path/"docs").mkdir()
    (tmp_path/"docs"/"guide.md").write_text("Guide")
    (tmp_path/".env").write_text("SECRET=never")
    app=FastAPI()
    @app.get("/public",name="public")
    def public():return {}
    @app.get("/private",name="private")
    def private():return {}
    tools={t.name:t.handler for t in context_tools(ProjectContext(tmp_path,documents=["docs/guide.md"]),app,route_names=["public"])}
    assert tools["documentation"]()=={"docs/guide.md":"Guide"}
    assert tools["routes"]()=={"public":{"path":"/public","methods":["GET"]}}
    assert context_tools(ProjectContext(tmp_path),app)[1].handler()=={}
