from pyweb import distributed


class NoDatabase:
    def transaction(self):
        raise AssertionError("Empty selections must not open a transaction")


def test_empty_channel_selection():
    assert distributed.BroadcastBus(NoDatabase()).channel_counts([]) == {}
