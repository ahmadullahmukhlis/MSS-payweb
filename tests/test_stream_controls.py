import unittest

from pyweb.collections import LazyCollection


class StreamTests(unittest.TestCase):
    def test_replay(self):
        seen = []
        view = LazyCollection(seen.append(i) or i for i in range(3)).remember()
        first = iter(view)
        self.assertEqual(next(first), 0)
        self.assertEqual(seen, [0])
        self.assertEqual(view.all(), [0, 1, 2])
        self.assertEqual(list(first), [1, 2])
        self.assertEqual(view.take(2).all(), [0, 1])
        self.assertEqual(seen, [0, 1, 2])

    def test_limit(self):
        view = LazyCollection(range(3)).remember(max_items=2)
        for _ in range(2):
            with self.assertRaises(ValueError):
                list(view)

    def test_timeout(self):
        source = iter(range(4))
        ticks = iter([0, 0, 1, 2])
        self.assertEqual(LazyCollection(source).take_until_timeout(2, clock=ticks.__next__).all(), [0])
        self.assertEqual(next(source), 1)

    def test_throttle(self):
        now = [0]
        def wait(delay):
            now[0] += delay
        stream = iter(LazyCollection(range(2)).throttle(5, clock=lambda: now[0], sleeper=wait))
        self.assertEqual(next(stream), 0)
        now[0] += 2
        self.assertEqual(next(stream), 1)
        self.assertEqual(now[0], 5)

    def test_packing(self):
        self.assertEqual(LazyCollection(["aa", "bb", "c", "d"]).chunk_by_weight(3).all(),
                         [["aa"], ["bb", "c"], ["d"]])
        with self.assertRaises(ValueError):
            LazyCollection(["long"]).chunk_by_weight(2).all()

    def test_recovery(self):
        def broken():
            yield 1
            raise OSError("offline")
        self.assertEqual(LazyCollection(broken()).rescue(OSError, lambda e: [str(e)]).all(),
                         [1, "offline"])
        with self.assertRaises(OSError):
            LazyCollection(broken()).rescue(ValueError, lambda e: []).all()
