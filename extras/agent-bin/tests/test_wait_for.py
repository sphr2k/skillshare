"""Tests for wait-for. No GitHub calls, no real sleeping."""
import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "wait-for"
wf = runpy.run_path(str(SCRIPT))
TIME = wf["time"]


def run(argv, gh=None, clock_step=30):
    """Run main(argv); returns (exit code, stdout lines). Time advances per sleep."""
    now = [0.0]
    out = io.StringIO()
    patches = [
        mock.patch.object(TIME, "sleep", lambda s: now.__setitem__(0, now[0] + s)),
        mock.patch.object(TIME, "monotonic", lambda: now[0]),
    ]
    if gh is not None:
        patches.append(mock.patch.dict(wf["main"].__globals__, {"gh_json": gh}))
    with contextlib.ExitStack() as stack:
        for p in patches:
            stack.enter_context(p)
        stack.enter_context(contextlib.redirect_stdout(out))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        with self_assert_exit() as code:
            wf["main"](argv)
    return code[0], [line.split(" ", 1)[1] if line[:2].isdigit() else line for line in out.getvalue().splitlines()]


@contextlib.contextmanager
def self_assert_exit():
    code = [None]
    try:
        yield code
    except SystemExit as exit_:
        code[0] = exit_.code
    else:
        raise AssertionError("main() did not exit")


class CmdTest(unittest.TestCase):
    def counter(self, tmp, outputs):
        """A command printing outputs[n] on its n-th call."""
        state = Path(tmp) / "n"
        script = (
            "import sys,pathlib;p=pathlib.Path(sys.argv[1]);n=int(p.read_text()) if p.exists() else 0;"
            "p.write_text(str(n+1));outs=sys.argv[2:];print(outs[min(n,len(outs)-1)])"
        )
        return [sys.executable, "-c", script, str(state), *outputs]

    def test_done_after_state_changes_and_prints_only_changes(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            code, lines = run(["cmd", "--done", "^ready$", "--", *self.counter(tmp, ["pending", "pending", "ready"])])
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["pending", "ready", "DONE ready"])

    def test_done_is_checked_before_fail(self):
        code, lines = run(["cmd", "--done", "success", "--fail", "^completed", "--", "echo", "completed success"])
        self.assertEqual((code, lines[-1]), (0, "DONE completed success"))

    def test_fail_state_ends_with_failed(self):
        code, lines = run(["cmd", "--done", "success", "--fail", "^completed", "--", "echo", "completed failure"])
        self.assertEqual((code, lines[-1]), (1, "FAILED completed failure"))

    def test_failing_command_is_not_terminal_and_times_out(self):
        code, lines = run(["cmd", "--done", "x", "--timeout", "90s", "--", sys.executable, "-c", "import sys; sys.exit(3)"])
        self.assertEqual(code, 124)
        self.assertTrue(lines[-1].startswith("TIMEOUT unreadable (exit 3"), lines)
        self.assertEqual(len(lines), 2)  # one state line, then TIMEOUT

    def test_timeout_above_twenty_minutes_is_rejected(self):
        code, _ = run(["cmd", "--done", "x", "--timeout", "21m", "--", "true"])
        self.assertEqual(code, 2)


class RunTest(unittest.TestCase):
    def gh(self, *answers):
        calls = []

        def fake(args):
            calls.append(args)
            return answers[min(len(calls) - 1, len(answers) - 1)]

        fake.calls = calls
        return fake

    def view(self, status, conclusion=None, jobs=()):
        return {"status": status, "conclusion": conclusion, "url": "https://github.com/o/r/actions/runs/7",
                "workflowName": "Release", "jobs": list(jobs)}, ""

    def test_success_is_done(self):
        gh = self.gh(self.view("in_progress"), self.view("completed", "success"))
        code, lines = run(["run", "7", "--repo", "o/r"], gh=gh)
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["Release run 7 in_progress",
                                 "Release run 7 completed success https://github.com/o/r/actions/runs/7",
                                 "DONE Release run 7 completed success https://github.com/o/r/actions/runs/7"])

    def test_failure_names_failed_jobs(self):
        jobs = [{"name": "build", "conclusion": "success"}, {"name": "deploy", "conclusion": "failure"}]
        code, lines = run(["run", "https://github.com/o/r/actions/runs/7"], gh=self.gh(self.view("completed", "failure", jobs)))
        self.assertEqual(code, 1)
        self.assertIn("(failed: deploy)", lines[-1])

    def test_workflow_and_sha_wait_for_the_run_to_appear(self):
        sha = "a" * 40
        gh = self.gh(([], ""), ([{"databaseId": 7, "createdAt": "2026-01-01T00:00:00Z"}], ""),
                     self.view("completed", "success"))
        code, lines = run(["run", "--workflow", "release.yml", "--sha", sha, "--repo", "o/r"], gh=gh)
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], "no run of release.yml on aaaaaaa yet")
        self.assertEqual(gh.calls[2][:2], ["run", "view"])

    def test_gh_error_is_not_terminal(self):
        gh = self.gh((None, "unreadable (exit 1: HTTP 502)"), self.view("completed", "success"))
        code, _ = run(["run", "7", "--repo", "o/r"], gh=gh)
        self.assertEqual(code, 0)

    def test_run_needs_exactly_one_target(self):
        code, _ = run(["run", "7", "--workflow", "x.yml", "--sha", "a" * 40, "--repo", "o/r"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
