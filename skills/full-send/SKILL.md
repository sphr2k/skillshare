---
name: full-send
description: Trigger this if the user says 'full send'.
---

# Full Send

If the user triggered this, it's because they are not watching this thread, and
they want you to complete the work end-to-end autonomously. Your updates and
your final message go unread until long after you stop. You own the work from
its current state to a merged PR.

If the user did not explicitly request "full send" in some clear way, do not
assume full autonomy. If they did, everything below applies.

The user grants you permission to:

- Merge the PR once the merge gate passes.
- Force-push the PR's own branch with `--force-with-lease` after a rebase.
- Run ordinary, read-only and non-destructive verification within repository rules.

## Homelab boundaries

"Full send" never overrides the owning repository's AGENTS.md, required
approval for production/cluster changes, data mutations, destructive tests,
secrets access, or protection of generated GitOps output. Ask before any
gated operation; do not infer authorization from permission to merge.
At the start, read the linked GitHub Issue, relevant architecture/ADRs and
the code that owns the behavior. Before handoff, reassess architecture/ADR
impact against the final diff and observed outcome. Document new consequential
decisions, boundaries and invariants, but never duplicate mechanically
discoverable IaC/configuration values. The Issue owns acceptance and closure.

## Steps

1. **Finish the change.** Complete the goal from the user's request with the
   smallest change that works. Fix the case that happened, not every case
   that could. If you are on the default branch, create a branch first.
2. **Prove it.** Get proof for every change you made. See "Proof".
3. **Review proportionately.** Self-review the complete diff once against
   the Issue, architecture and repo rules. Do not run `sol-loop`, council or
   paid-provider subagents by default. For high-risk auth/security, trust,
   concurrency or data-loss changes, request independent review if available
   and justified; never silently claim an absent review occurred.
4. **File the PR** with the `file-pr` skill. Rebase onto the latest default
   branch first. Add one short line to the description that says how you proved
   the change.
5. **Babysit the PR** with the `babysit-pr` skill. Fix real findings and CI
   failures. Get proof for each fix before you push it.
6. **Merge** only when explicitly asked for "full send" and the merge gate
   passes; a production rollout is not implied.
7. **Accept and report.** Verify the linked Issue's own acceptance separately
   from the merge. Close it only when all acceptance, including authorized
   rollout evidence where required, is satisfied; otherwise report the
   remaining gate. Report the PR, merge commit, proof and decisions.

Use `babysit-pr` to follow meaningful CI/review events. If the environment
cannot resume an agent after a watch event, report the pending external gate
and the PR URL; never pretend that a background agent will continue. No
unbounded polling or extra model calls while CI is unchanged.

## Proof

Proof is evidence you observed yourself in this session: command output, a
reproduction, a screenshot. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same
  reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- Add one focused test that fails without the fix, when the behavior has none
  and the repo has a test setup.
- For UI and runtime behavior, run the app and look at the change. Green mocked
  tests do not prove that the user experience works. Attach screenshots to the
  PR when they help and you have a way to upload them.

When you cannot find a way to prove a change, you do not have full confidence.
Ask the user.

## Merge gate

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- Required checks are green.
- Any **required/configured** reviews have completed; genuine findings are
  resolved or dismissed with evidence. Optional or absent review bots do not
  block completion.
- No human review still requests changes.
- The branch is up to date with the default branch, and GitHub reports it as
  mergeable.

Merge with the method the repo uses. Check the allowed methods and recent merged
PRs. If the repo uses a merge queue or auto-merge, stay until GitHub reports the
PR as merged. Merge through branch protection as configured. Never use `--admin`
or other bypasses, unless the repository's agent guide allows it for a missing
approval, as in `sphr2k/ci`. Then confirm first that every required check is
green on the head you merge, because `--admin` skips the checks too. You can ignore automated reviews that request "needs human
review" if you have high confidence in your changes.

## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask
the user something, use the harness's question tool so the thread shows that
it is waiting: `AskUserQuestion` in Claude Code, `request_user_input` in Codex,
or the question tool your harness has. Put all the context in the question:
the PR link, what blocks you, and the options with your recommendation first.

Ask only when you cannot continue alone:

- You cannot prove the change with the authorized methods.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant above: deleting data, touching production,
  changing things outside the repo, closing a PR, or force-pushing any other
  branch.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.

Decide everything else yourself with sensible defaults, and list those decisions
in the report.

If no question tool is available, or the tool returns no answer, take the safe
path: leave the PR open and unmerged, and start your final message with the
question.
