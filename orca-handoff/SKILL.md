---
name: orca-handoff
description: Coordination protocol for working alongside another AI coding agent (Claude Code, opencode, Antigravity) in a shared Orca worktree. Use whenever a .orca-handoff/ directory exists at the repository root, when the user mentions Orca, a handoff, or passing work to the other agent, and before editing any file in a repository where another agent may be active.
user-invocable: true
---

# Orca Handoff Protocol

Several coding agents share one git worktree through the Orca app. There is no
file lock. If two agents write at the same time, changes are silently
overwritten. This protocol prevents that.

`.orca-handoff/STATE.md` is the single source of truth — not your own chat
history, which the other agents cannot see.

## Who you are

Your identity is the harness you run in, written in lowercase:

| Harness | Identity |
|---|---|
| Claude Code | `claude` |
| opencode | `opencode` |
| Antigravity | `antigravity` |

## Before doing anything

1. Read `.orca-handoff/STATE.md`.
2. Compare `HOLDER` with your identity.
   - **`HOLDER` is you** → proceed with the items under `NEXT`.
   - **`HOLDER` is another agent** → do not edit any file. Report to the user
     who holds the baton and what they are working on, then stop.
   - **File missing** → you hold the baton. Create it using the template below.
3. Run `git status`. An unexpected dirty tree means another agent stopped
   without committing — report it and ask before continuing.

## Scope rules

- Work only on the items listed under `NEXT`.
- Touch only the paths your role owns (see `ROLES` in `STATE.md`).
- Never touch paths listed under `CONSTRAINTS`.
- Anything you notice but were not asked to fix goes in `FINDINGS.md`, tagged
  with your identity. Do not fix it.
- A bug found in a path another agent owns (e.g. a test exposes a bug in
  non-test code) is a finding: describe the failing case in `FINDINGS.md` and
  hand the baton to the owner. Do not change their code, and never weaken or
  skip a test to make it pass.

## Before you stop — all three steps, in order

Never stop mid-edit. "Stopping" includes finishing, hitting a blocker, and
handing back to the user.

1. **Commit.** `git add -A && git commit -m "wip(<identity>): <what changed>"`
   This is what protects the other agent from overwriting your work.
2. **Update `STATE.md`** (it is not committed, see below). Set `HOLDER` to
   whoever works next, set `COMMIT` to the new short SHA, append what you finished to `DONE` with evidence, and
   rewrite `NEXT` as instructions written *for the next agent*, who has none
   of your context.
3. **Say so.** Tell the user the baton has moved and what to paste into the
   other pane, typically:
   `read .orca-handoff/STATE.md and continue`

## Writing a good NEXT

The next agent starts from zero. Each item must name the file to touch, what
"done" looks like, and how to verify it. Write facts you already established so
they are not rediscovered.

Bad: `write tests for upload`
Good: `add cases to internal/.../document_svc_test.go TestUpload for a PDF
sent to a slot that accepts only images (expect 400 UNSUPPORTED_FILE_TYPE);
the fake repo in that file already serves slot_receipt; verify with
go test -race -count=1 ./internal/...`

## Division of labour

The roles of this task are written under `ROLES` in `STATE.md` and win over
the defaults below. Default split:

- Production code, wiring, anything proven by a build → **claude**
- Unit tests (`*_test.go`, `*.test.ts`, fixtures, fakes, mocks) → **opencode**
- Anything proven only by looking at a rendered screen → **antigravity**

If work assigned to you is clearly another role's kind, say so in `NEXT`, move
the baton, and stop rather than doing it badly.

## For the tests role

- Test the behaviour the spec (`docs/`) and the code comments promise, not the
  current implementation's accidents.
- Table-driven cases; assert status and error code, not message wording.
- Follow the conventions of the test files next to you (fakes, helpers,
  naming). Do not add test dependencies without asking the user.
- Done means the project's test command is green, run with `-race` for Go.
  Paste the pass count into `DONE`.

## STATE.md template

```markdown
## HOLDER: claude
## COMMIT: <short sha>
## ROLES
- claude: production code (everything except *_test.go)
- opencode: unit tests (*_test.go)
## DONE
- [claude] <what changed> — <evidence, e.g. tests 12/12 pass>
## NEXT
- <instruction written for the next agent>
## CONSTRAINTS
- do not modify <path>
```

## Creating the directory

```sh
mkdir -p .orca-handoff
touch .orca-handoff/FINDINGS.md
printf '%s\n' '.orca-handoff/' >> .git/info/exclude
```

`TASK.md` holds the original goal and its acceptance criteria and is written
once, at the start. `STATE.md` changes on every handoff. `FINDINGS.md` is
append-only, by any agent.

`.orca-handoff/` never goes into git: it is listed in `.git/info/exclude`
(local, not `.gitignore`), so `git add -A` skips it. Never `git add -f` it.
The agents share it through the worktree on disk; delete it when the task ends.
