---
name: babysit-pr
description: Follow a PR's required CI checks and real review feedback to a merge-ready result using gh. Use for babysitting a PR or as part of full-send/full-stop.
---

# Babysit PR

AI review bots are optional. Codex + `gh` and the repository's required CI
are sufficient for a normal change. Respect existing required human reviews;
do not add a paid or separate-model review requirement.

## Waiting

Never write your own watcher, polling loop, or `sleep` loop. Use one watcher
per PR. Every watcher on a GitHub account shares one rate limit.

**If a `watch_pull_request` tool exists (T3 Code), it is the only way to wait
on a PR.** This holds even when the tool is deferred: load it, do not skip it.
In T3 Code never use `pr-wait`, `gh event listen`, `gh pr checks --watch`,
`gh run watch`, a Monitor or a background poll for a PR, not even "briefly"
or "just this once". Use `pr-wait` only when no `watch_pull_request` tool
exists.

### In T3 Code: `watch_pull_request`

Handle the existing checks and comments first. Then call
`watch_pull_request` and end your turn. T3 Code wakes you with a message when
a check fails, the required checks pass, someone comments or reviews, or the
branch conflicts.

- **Only the thread that owns the PR watches it.** If you are a delegated
  child task (a reviewer, a Sol round, any `delegate_task` child), never call
  `watch_pull_request`. The parent owns the PR. Do not watch PRs you are not
  working on.
- **A wake is news, not a merge decision.** Check the merge gate yourself.
- **Unwatch when you hand off.** A watched thread stays in Working and out of
  the user's inbox. When you stop (ready, blocked, or asking the user a question),
  call `unwatch_pull_request` first. A merge or close ends the watch on its
  own.
- **"Stopped watching, could not read it"** usually means GitHub's rate limit
  is used up. Run `gh api rate_limit --jq .resources.graphql` before you
  watch again. If `remaining` is near 0, wait for `reset` with one background
  command, then watch again. Never watch again in a tight loop.

### Everywhere else: `pr-wait`

Wait with `scripts/pr-wait` from this skill's directory (use its absolute
path).

```bash
pr-wait <pr> [--repo owner/name] [--until ready|green|any-change]
```

It prints one line per real event. It exits 0 when the `--until` condition is
met or the PR merges, 1 when it needs you (a required check failed, conflicts,
unresolved threads, PR closed), and 2 on bad input.

- `green` (default): required checks green or **no applicable checks**.
  With no checks, output explicitly says so; it is **not test evidence**.
  Inspect unresolved review threads separately before handoff.
- `ready`: optionally wait for a configured Greptile/Macroscope review;
  never invoke it for a repo without these bots.
- `any-change`: exit on the first event.

It wakes on GitHub's PR event stream (`gh event listen`) instead of polling
every few seconds, with a slow poll for comments and base moves, and falls back
to plain polling where the event API is unavailable. Never wrap it in your own
`gh event listen` or loop.

In Codex, use the available command/monitor tooling. Do not promise
autonomous resumption when the harness cannot wake the agent. If no monitor
is available, inspect the current PR and report an external pending gate
rather than running a long unobservable polling session.

Start it again after you push, after you handle an exit 1, and after a resume.
It remembers what it already reported, so nothing that arrived in between is
lost. If it says another pid already watches the PR, do not start a second one.
Kill the old one only if its events do not reach you.

With either watcher: when an event needs no action, end your turn without a
message. Never post or say "still waiting".

## GitHub rate limits

`gh pr create`, `gh pr view`, and `gh pr checks` use GraphQL. When GraphQL is
used up, the REST limit is separate and usually still has room. Use
`gh api repos/<owner>/<repo>/pulls/<n>` to read a PR, and
`gh api repos/<owner>/<repo>/commits/<sha>/check-runs` for checks.

## Reviews

Review every **unresolved** finding against the current diff, regardless of
when it was posted. A newer push does not invalidate an older real finding;
only an actual fix, changed scope, or written dismissal does. Handle new CI
failures and comments as events, but do not ignore still-open review threads.
Verify bot findings against the source before changing code. Fix real findings
and CI failures, distinguish repository failures from infrastructure flakes,
and reply with a written reason when dismissing false positives.

If the repo has `.macroscope/check-run-agents/*.md`, read those rules before you
reply to a Macroscope finding. Its findings cite them.

CodeRabbit is advisory. Treat its findings like any other finding, but never
wait for it and never hold a merge for it.

If a review bot leaves feedback you believe is not worth addressing, reply with
a written reason and resolve the comment. Use the `leaving-pr-comments` skill
for every comment posted on the user's behalf.

Screenshots and videos help as well, when you have a way to upload them.

Keep the PR at the size the user's goal needs. Review loops tend to grow a
PR one cheap-looking fix at a time. Fix real bugs in the intended case.
Decline the rest with a written reason, and list them as follow-ups:
unneeded tests, guards for edge cases that do not matter, extra integration
or compatibility, and small performance costs. Prefer the fix that deletes or
narrows code.

## Base branch and merging

Keep an eye on changes to `main` and rebase when needed. `pr-wait` reports when
new base commits touch this PR's files, and when the PR becomes BEHIND or DIRTY.
`watch_pull_request` reports conflicts only, so check for BEHIND yourself
before you call the PR ready.
If an overlapping PR makes this one obsolete, stop monitoring, report it to the
user, and ask before closing the PR unless closure was explicitly authorized.

If nothing has changed, stay quiet rather than posting filler comments. Stop
when `pr-wait` exits 0, or in T3 Code when the merge gate passes on the latest
head. Merge only when the user explicitly requested it or the global rules
enable automerge for this repo; otherwise report that the PR is ready. Right before a merge, run `git fetch` and
check the PR again. Never merge when it is BEHIND or DIRTY, or when base commits
that landed after the last green run touch this PR's files. Rebase, push, and
wait for green again.
