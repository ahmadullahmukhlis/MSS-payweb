from sqlalchemy.dialects import mysql, postgresql
from sqlalchemy.schema import CreateTable
from pyweb.passkeys import Passkey
from pyweb.scaffold import new_project
from pyweb import Database
from pyweb.migrations import Migrator
from sqlalchemy import inspect
import pytest


def test_passkey_index_uses_ascii_binary_on_mysql():
    sql = str(CreateTable(Passkey.__table__).compile(dialect=mysql.dialect())).lower()
    assert 'varchar(1024) character set ascii collate ascii_bin' in sql
    assert 'varchar(1024)' in str(CreateTable(Passkey.__table__).compile(dialect=postgresql.dialect())).lower()


@pytest.mark.parametrize('kit', ['react', 'vue', 'svelte', 'vanilla'])
def test_vite_loopback(tmp_path, monkeypatch, kit):
    monkeypatch.chdir(tmp_path)
    config = (new_project('demo', kit) / 'frontend/vite.config.js').read_text()
    assert "host:'127.0.0.1'" in config
    assert 'strictPort:true' in config


def test_nuxt_waits_for_hydration(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = (new_project('demo', 'nuxt') / 'frontend/app/app.vue').read_text()
    # The routed workspace is created only after Vue hydration, not in SSR markup.
    mounted=template.split("onMounted(async()=>{",1)[1].split("watch(()=>route.path",1)[0]
    assert "await import(" in mounted
    assert "if(!active)return;" in mounted
    assert "dispose=mountRoutedWorkspace(root.value," in mounted
    assert mounted.index("await import(")<mounted.index("if(!active)return;")<mounted.index("dispose=mountRoutedWorkspace")
    assert "onBeforeUnmount(()=>{active=false;dispose?.();})" in template
    assert '<template><div ref="root"></div><NuxtPage/></template>' in template
    adapter=(tmp_path/'demo/frontend/public/routes/mount-native.js')
    assert adapter.is_file()
    source=adapter.read_text()
    assert "document.createElement('mss-workspace')" in source
    assert "host.append(node)" in source
    assert "detach();node.remove();" in source


def test_all_generated_migrations_rollback(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = new_project('demo', 'api')
    db = Database('sqlite:///' + str(root.resolve() / 'database/integration.sqlite'))
    m = Migrator(db, root / 'database/migrations')
    m.upgrade()
    applied = m.status()
    assert applied and all(done for _, done in applied)
    for _ in applied:
        assert m.rollback()
    assert not m.rollback()
    assert set(inspect(db.engine).get_table_names()) == {'pyweb_migrations'}
