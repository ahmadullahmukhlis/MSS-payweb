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
    assert 'onMounted' in template
    assert ':disabled="!mounted"' in template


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
