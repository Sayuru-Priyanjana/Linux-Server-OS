---
name: infra-os
description: Infra-OS project workflow (Debian immutable server OS + k3s + modules). Use at the START of every session in this repo, when resuming work, when the user says "continue", "where were we", "checkpoint", "wrap up", or asks to plan/do a backlog task, touch the dev VM, or update progress.
---

# Infra-OS session workflow

Goal: resume cheaply, never lose context between sessions, keep PM tiny.

## 1. Start of session (always, ~1 tool call)
Run `python3 pm/pm.py brief`. It prints: last checkpoint + NEXT step, log lines the user
added by hand since then, items changed since, git commits/diffs since, uncommitted files,
active + top todo items. Treat "log since checkpoint" and git diffs as the user's manual
work: account for it before continuing. Do NOT read docs/*.md in full unless needed:
grep the section you need (`grep -n "## " docs/*.md` for headings).

Then ask/confirm with the user which mode: **learn/discuss**, **plan**, or **do task #N**.

## Mentor sessions (separate learning agent)
The user runs `./learn` (= `claude --agent mentor`) in parallel for discussion. It writes only `notes/`,
`notes/adr-drafts/`, backlog ideas (`@me`, "from mentor") and log lines. At session start, if brief shows new
`notes/adr-drafts/*`, offer to promote them to `docs/adr/` and update PROJECT-RECORD decisions.

## 2. During work
- Move items: `pm.py mv N doing` when starting, `done` when finished, `blocked` + `note` if stuck.
- New idea or scope creep → `pm.py add "..." -p P2` (backlog), don't do it now. MVP scope is fixed.
- Decisions → short ADR in `docs/adr/NNN-title.md` (Context / Decision / Consequences, ≤ 30 lines),
  and `pm.py log "ADR-NNN: decided X"`.
- Learning sessions → put durable takeaways in `notes/<topic>.md` (short bullets), not the chat only.
- Owners: `me` = user does it by hand, `claude` = this session, `agent` = delegate to subagent.
  For `me` items, explain/teach and let the user do it; don't do it for them unless asked.

## 3. Dev VM
- `ssh infra-vm` (key auth, alias in ~/.ssh/config; 192.168.122.10, user sayuru, Debian 13).
  Specs 2 vCPU / 4 GB / 28 GB. Passwordless sudo for sayuru is enabled (`sudo -n` works).
- libvirt domain: `"Infra OS dev"`. Before risky VM changes, snapshot:
  `virsh -c qemu:///system snapshot-create-as "Infra OS dev" <name> "<desc>"`
  Snapshots: clean-debian13 (fresh OS), dev-access (+key, +nopasswd sudo).
  Revert: `virsh -c qemu:///system snapshot-revert "Infra OS dev" <name>`. Record snapshot name in checkpoint `--vm`.
- Keep VM setup scripts in `vm/` in the repo (reproducible), not only ad-hoc commands.

## 4. Breakpoint / end of session (when task done, context getting long, or user says wrap up)
1. Update item statuses/notes.
2. Update `docs/PROJECT-RECORD.md` if any environment, access/key, snapshot, backup, decision or tool changed
   (+ one line in its Change history). Never write secrets there, only their location.
   If tooling or workflow changed (board, mentor, skill, launchers), update `docs/HOW-TO.md` too.
3. `git add -A && git commit -m "<what changed>"` (local repo; commit freely, never push unless asked).
4. `python3 pm/pm.py checkpoint "<1-line what was done>" --next "<exact next step>" [--vm <snapshot>]`
5. Tell the user: done, next step, and that a new session can resume with "continue".

Keep checkpoints specific enough that a fresh session with zero chat history can continue.

## PM tool reference
`pm.py brief | ls [-p P0] [-s todo] [-o me] | show N | add "t" -p P0 -o claude [-s todo] [-n notes]
| mv N STATUS | set N k=v | note N "txt" | log "txt" [-w me] | checkpoint "sum" --next "..." | serve`
Web board for the user: `python3 pm/pm.py serve` → http://127.0.0.1:8765 (data: pm/board.json).
