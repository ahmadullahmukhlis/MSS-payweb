from unittest.mock import MagicMock,patch
from pyweb.queue import Queue

def test_worker_only_claims_registered_names():
    db=MagicMock()
    worker=Queue(db)
    with patch("pyweb.queue_callbacks.reconcile",return_value=False):
        assert worker.once() is False
        db.transaction.assert_not_called()
        worker.register("local",lambda payload:None)
        session=db.transaction.return_value.__enter__.return_value
        session.scalars.return_value.first.return_value=None
        assert worker.once() is False
        assert ["local"] in session.scalars.call_args.args[0].compile().params.values()
        assert ["local"] in session.execute.call_args.args[0].compile().params.values()
