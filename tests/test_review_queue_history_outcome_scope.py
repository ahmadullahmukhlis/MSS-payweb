from contextlib import contextmanager
from unittest.mock import Mock
from pyweb.queue_history import history

def test_history_filters_unknown_outcomes():
    session=Mock()
    session.execute.return_value.__iter__=Mock(return_value=iter([]))
    session.execute.return_value.all.return_value=[]
    class DB:
        @contextmanager
        def transaction(self):yield session
    history(DB(),minutes=1,end_minute=1)
    for call in session.execute.call_args_list:
        sql=str(call.args[0].compile(compile_kwargs={"literal_binds":True}))
        assert "outcome IN" in sql
