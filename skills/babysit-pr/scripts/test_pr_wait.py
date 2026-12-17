"""Focused regressions for the upstream-derived PR watcher; no GitHub calls."""
import runpy
import unittest
from unittest import mock
from pathlib import Path

module = runpy.run_path(str(Path(__file__).with_name("pr-wait")))
Watcher = module["Watcher"]
EventListener = module["EventListener"]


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


def fake_listener(script):
    listener = EventListener("https://github.com/sphr2k/example/pull/21")
    listener.command = ["sh", "-c", script]
    listener.debounce = 0
    return listener


class EventListenerTest(unittest.TestCase):
    def test_attach_then_event_wake_the_watcher(self):
        listener = fake_listener(
            'echo "Listening for events." >&2; sleep 0.2; '
            'echo com.github.pull_request.review.submitted.v1; sleep 5'
        )
        listener.start()
        try:
            self.assertEqual(listener.wait(3), "attached")
            self.assertEqual(listener.wait(3), "event")
            self.assertEqual(listener.wait(0.2), "timeout")
        finally:
            listener.stop()

    def test_listener_that_never_attaches_falls_back_to_polling(self):
        listener = fake_listener('echo "event subscriptions are not enabled" >&2; exit 1')
        with mock.patch.object(module["time"], "sleep"):  # skip restart backoff
            listener.start()
            for _ in range(5):
                listener.wait(3)
        self.assertFalse(listener.enabled)


class PauseTest(unittest.TestCase):
    class Listener:
        enabled = True

        def __init__(self, wake="timeout"):
            self.wake, self.timeouts = wake, []

        def wait(self, timeout):
            self.timeouts.append(timeout)
            return self.wake

    def watcher(self, wake="timeout"):
        w = Watcher("sphr2k/example", 21, "green", 20, fallback=300)
        w.listener = self.Listener(wake)
        return w

    def test_settled_pr_waits_for_an_event(self):
        w = self.watcher()
        w.prev_settled = True
        w.pause(failed=False)
        self.assertEqual(w.listener.timeouts, [300])

    def test_changing_checks_poll_again_soon(self):
        w = self.watcher()
        w.prev_settled = False
        w.pause(failed=False)
        self.assertEqual(w.listener.timeouts, [20])

    def test_an_event_is_followed_by_one_quick_poll(self):
        w = self.watcher(wake="event")
        w.prev_settled = True
        w.pause(failed=False)  # woken by the event
        w.listener.wake = "timeout"
        w.pause(failed=False)  # quick follow-up
        w.pause(failed=False)  # back to waiting
        self.assertEqual(w.listener.timeouts, [300, 20, 300])


if __name__ == "__main__":
    unittest.main()
