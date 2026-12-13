# Infra-OS: how to work in this project

How to open the PM board, how to use the learning agent, and how Claude sessions start fresh without losing context.
Keep this file up to date whenever the tooling changes.

_Last updated: 2026-12-13_

## Quick reference

| I want to… | Do this |
|---|---|
| See or edit the backlog | `./board` → opens http://127.0.0.1:8765 |
| Start development work with Claude | `claude` in `~/Projects/Infra-OS`, then say **"continue"** |
| Learn, discuss, ask "what if" | `./learn` in a second terminal |
| Stop a session safely | Say **"checkpoint"** or **"wrap up"** before closing |
| Record something I did by hand | Type it in the board's log box, or run `python3 pm/pm.py log "..." -w me` |
| Find where keys, snapshots, backups, decisions are | `docs/PROJECT-RECORD.md` |
| Undo a broken VM | `virsh -c qemu:///system snapshot-revert "Infra OS dev" dev-access` |

## 1. PM board

**Open:**
```sh
cd ~/Projects/Infra-OS
./board                         # starts the server and opens the browser; Ctrl+C to stop
# or: python3 pm/pm.py serve    # then open http://127.0.0.1:8765
```
It listens only on 127.0.0.1, so only this machine can reach it. All data is in `pm/board.json`, a plain file committed to git.

**Use:**
- **Columns:** backlog → todo → doing → blocked → done. Drag a card to move it.
- **Click a card** to edit its title, phase (P0, P1…), owner, status and notes. **+ Item** adds a new one.
- **Owner color:** orange = `me` (you do it by hand), blue = `claude` (main session), green = `agent` (delegated).
- **Filters** at the top: phase and owner.
- **Log box:** write what you did by hand, e.g. "installed RAUC on VM manually". The next Claude session reads it.
  Yellow lines are **checkpoints**, written by Claude at the end of a session, with the next step.

**Command line** (what Claude uses; you can use it too):
```sh
python3 pm/pm.py brief                       # summary: last checkpoint, changes since, active work
python3 pm/pm.py ls -p P0 -s todo            # filter by phase / status / owner (-o me)
python3 pm/pm.py add "title" -p P0 -o me     # new item
python3 pm/pm.py mv 7 doing                  # change status
python3 pm/pm.py note 7 "text"               # add a note to an item
python3 pm/pm.py log "text" -w me            # log a line as you
```

## 2. Learning agent (mentor)

A separate Claude session for learning and planning. It runs alongside the main development session and does not get in its way.

**Open** (in a second terminal):
```sh
cd ~/Projects/Infra-OS
./learn
```

**Ask anything:** "What is OSTree?", "What if we used Argo CD instead of Flux?", "What about Longhorn on a 4 GB node?",
"Help me plan the image build pipeline", "Explain what the main session did yesterday".

**What it knows:** at its first answer it reads the board summary, `docs/PROJECT-RECORD.md`, and only the plan, ADR and notes sections that matter to your question.

**What it can and can't do:**

| It can | It must not |
|---|---|
| Read all project files, search the web | Change code, scripts, `vm/`, `.claude/`, ADRs |
| Look at the VM read-only (status, logs, free RAM) | Install or configure anything on the VM, snapshot or revert |
| Write learning notes in `notes/<topic>.md` | Commit, reset or checkout git |
| Draft decisions in `notes/adr-drafts/` | Move or edit board items |
| Add ideas to the backlog (marked "from mentor") and log conclusions | |

These limits are instructions in the agent's definition, not hard blocks.

When you decide something with the mentor, it writes a draft ADR. The next main session sees it and offers to turn it into a formal ADR in `docs/adr/`.

Definition: `.claude/agents/mentor.md`. Launcher: `./learn` (= `claude --agent mentor -n mentor`).

## 3. How sessions resume without losing context

Claude does not remember earlier chats. Instead, the project keeps its own memory in files, and every session reads a small summary of it at the start.

### The memory layers

| Layer | File | Who writes it | Read when |
|---|---|---|---|
| Project rules | `CLAUDE.md` | Claude (rarely) | Automatically at every session start |
| Workflow | `.claude/skills/infra-os/SKILL.md` | Claude (rarely) | At session start, and on "continue", "checkpoint", "wrap up" |
| State + checkpoints | `pm/board.json` (via `pm.py brief`) | Claude, you (board) | Session start: one short command |
| Your manual changes | git history + board log | You, Claude | Shown by `pm.py brief` (commits, changed files, log since checkpoint) |
| Where things are | `docs/PROJECT-RECORD.md` | Claude at checkpoints | When needed |
| Decisions | `docs/adr/` | Claude (from drafts) | When needed |
| Learning | `notes/` | Mentor, you | When needed |
| Claude's personal memory | `~/.claude/projects/…/memory/` | Claude | Automatically (preferences, workflow) |

### Starting a session

```text
$ claude
> continue
```
Claude runs `python3 pm/pm.py brief`, which prints:
- the **last checkpoint** and its **NEXT** step
- **log lines since then**, including what you wrote on the board
- **items changed** since then
- **commits and changed files** since then, which is how it notices your manual edits
- **uncommitted files**, active items and the top todo items

Then it asks whether you want to **learn/discuss**, **plan**, or **do task #N**.
You can also be direct: "do #4", "let's plan the CI lab", "what changed since last time?".

### During a session
- Claude moves board items as it works (`doing` → `done`, or `blocked` with a note).
- New ideas go into the backlog instead of being done now. The MVP scope is fixed.
- Before risky VM changes, Claude takes a libvirt snapshot.

### Ending a session (the breakpoint)
Say **"checkpoint"** or **"wrap up"**, or Claude does it when a task finishes or the chat gets long:
1. Updates item status and notes.
2. Updates `docs/PROJECT-RECORD.md` if anything changed: VM, keys, snapshots, backups, decisions, tools.
3. Commits everything to the local git repo.
4. Writes a **checkpoint**: what was done + the exact next step (+ VM snapshot name).

The next session, with zero chat history, can continue from that checkpoint.

### If you work by hand between sessions
- **Files in the repo:** just edit them. Git shows the diff next time. Committing is optional.
- **Things outside the repo** (VM changes, decisions, things you tried): add one line to the board log.
  Otherwise Claude cannot know about them.

### Tips for saving tokens
- Start a **new session per task** rather than one very long chat. Checkpoints make this cheap.
- Use the **mentor** for long discussions, so the main session's context stays focused on building.
- Say "checkpoint" before `/clear` or closing the terminal.

## 4. Files and folders

```text
Infra-OS/
├── CLAUDE.md                 # auto-loaded project rules
├── board                     # ./board → PM web board
├── learn                     # ./learn → mentor session
├── .claude/skills/infra-os/  # main session workflow
├── .claude/agents/mentor.md  # learning agent
├── pm/pm.py, pm/board.json   # PM tool + data
├── docs/                     # plan, PROJECT-RECORD.md, HOW-TO.md (this file), adr/
├── notes/                    # learning notes, adr-drafts/
└── vm/                       # reproducible VM setup scripts
```
