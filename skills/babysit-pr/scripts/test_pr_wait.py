"""Focused regressions for the upstream-derived PR watcher; no GitHub calls."""
import runpy
import unittest
from pathlib import Path

module = runpy.run_path(str(Path(__file__).with_name("pr-wait")))
Watcher = module["Watcher"]


class Completed(Exception):
    def __init__(self, code, lines):
        self.code, self.lines = code, lines


class WatcherNoChecksTest(unittest.TestCase):
    def watcher(self, checks):
        w = Watcher("sphr2k/example", 21, "green", 5)
        w.required = set()
        w.fetch_checks = lambda: checks
        w.fetch_pr = lambda: {
            "state": "OPEN", "url": "https://github.com/sphr2k/example/pull/21",
            "headRefOid": "abcdef1234567890", "baseRefName": "main",
            "baseRef": {"target": {"oid": None}}, "mergeStateStatus": "CLEAN",
            "author": {"login": "example"}, "viewer": "agent",
            "comments": {"nodes": []}, "reviews": {"nodes": []},
            "reviewThreads": {"nodes": []},
        }
        w.finish = lambda code, lines=(): (_ for _ in ()).throw(Completed(code, lines))
        return w

    def test_empty_ci_reaches_explicit_no_check_gate_after_stable_polls(self):
        w = self.watcher({})
        w.poll()  # First snapshot is not sufficient.
        with self.assertRaises(Completed) as result:
            w.poll()
        self.assertEqual(result.exception.code, 0)
        self.assertIn("no applicable CI checks", str(result.exception.lines))

    def test_pending_ci_does_not_pass(self):
        w = self.watcher({"buildkite": {"bucket": "pending", "link": "https://example.org"}})
        w.poll()
        w.poll()  # Still pending; must not finish.

    def test_passing_ci_requires_stable_second_poll(self):
        w = self.watcher({"buildkite": {"bucket": "pass", "link": "https://example.org"}})
        w.poll()
        with self.assertRaises(Completed) as result:
            w.poll()
        self.assertEqual(result.exception.code, 0)
        self.assertIn("pass", str(result.exception.lines))


if __name__ == "__main__":
    unittest.main()
