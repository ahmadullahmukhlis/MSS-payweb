"""Regression for the Factory declaration boundary."""
from pyweb.advanced import Factory


def test_factory_create_many_and_raw_are_independent():
    class Session:
        def add_all(self, objects):
            self.objects = objects

        def flush(self):
            self.flushed = True

    factory = Factory(dict, lambda: {"name": "default"})
    session = Session()
    objects = factory.create_many(session, 2, name="created")
    assert objects == [{"name": "created"}, {"name": "created"}]
    assert session.objects is objects
    assert session.flushed
    assert factory.raw(name="raw") == {"name": "raw"}
