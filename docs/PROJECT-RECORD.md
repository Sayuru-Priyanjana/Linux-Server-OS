# Infra-OS project record

The single place that says **where everything is**: environments, access, keys, snapshots, backups, decisions, tooling and change history.
Rule: update this file whenever any of these change. **Never put passwords, private keys or tokens here**, only where they are kept.

_Last updated: 2026-12-13_

## 1. Environments

| Name | What | Where / how | Specs | Notes |
|---|---|---|---|---|
| Host | Arch Linux workstation (user `sayuru`) | local | — | Runs libvirt/KVM, Claude sessions, PM board |
| Dev VM | libvirt domain `Infra OS dev` | `192.168.122.10` (libvirt default NAT) | 2 vCPU, 4 GB RAM, 28 GB disk | Debian 13.8, hostname `infra-os-dev` |

Dev VM disk image: `/var/lib/libvirt/images/Infra OS dev.qcow2`

## 2. Access

| What | Location | Notes |
|---|---|---|
| SSH key for dev VM | `~/.ssh/infra_os_vm` (private), `~/.ssh/infra_os_vm.pub` (public) | ed25519, no passphrase, comment `infra-os-dev`. Created 2026-12-13 |
| SSH alias | `~/.ssh/config` → `Host infra-vm` | `ssh infra-vm` = `sayuru@192.168.122.10` with the key above |
| Authorized on VM | `/home/sayuru/.ssh/authorized_keys` on VM | Installed with ssh-copy-id |
| VM user password | Known by the user only, not stored anywhere | Password SSH login still enabled (to disable: backlog #23) |
| sudo on VM | `/etc/sudoers.d/90-sayuru-nopasswd` | `sayuru ALL=(ALL) NOPASSWD:ALL`. Setup: `vm/01-dev-access.sh` |

## 3. VM snapshots (libvirt, internal, include RAM)

| Snapshot | Date | State | Use |
|---|---|---|---|
| `clean-debian13` | 2026-12-13 18:05 | Fresh Debian 13.8 + SSH key only | Back to a pristine OS |
| `dev-access` | 2026-12-13 | + passwordless sudo | **Default restore point** for normal work |

```sh
virsh -c qemu:///system snapshot-list   "Infra OS dev"
virsh -c qemu:///system snapshot-create-as "Infra OS dev" <name> "<description>"
virsh -c qemu:///system snapshot-revert "Infra OS dev" <name>
```

## 4. Backups

| What | Where | How / frequency | Status |
|---|---|---|---|
| Project repo (code, docs, PM data) | Local git repo `~/Projects/Infra-OS/.git` | Commit at each checkpoint | ⚠ local only, no remote or off-host copy yet |
| Dev VM | libvirt snapshots (section 3), same disk as host | Before risky changes | ⚠ not a real backup: lost if the host disk fails |

## 5. Decisions

| ID | Decision | Status | Where |
|---|---|---|---|
| D-1 | Dev VM uses key SSH and passwordless sudo for agents | Done 2026-12-13 | board #2, `vm/01-dev-access.sh` |
| ADR-001 | Base: Debian 13, k3s only, x86_64 first | To write | board #6 |
| ADR-002 | Immutable update method: RAUC vs OSTree | Open | board #7, #8 |

Formal ADRs: `docs/adr/`. Drafts from mentor sessions: `notes/adr-drafts/`.

## 6. Project tooling

| Tool | Location | Use |
|---|---|---|
| User guide | `docs/HOW-TO.md` | How to open the board and mentor, how sessions resume |
| PM board | `pm/pm.py`, data `pm/board.json`, launcher `./board` | `./board` or `python3 pm/pm.py serve` → http://127.0.0.1:8765. Claude: `pm.py brief` |
| Main dev workflow | `.claude/skills/infra-os/SKILL.md` | Session start, breakpoints, checkpoints |
| Mentor (learning) agent | `.claude/agents/mentor.md`, launcher `./learn` | Separate session for discussion; read-only, writes `notes/` |
| Learning notes | `notes/` | Written by mentor or user |
| VM setup scripts | `vm/` | Reproducible VM changes |
| Plan | `docs/Lightweight server OS product roadmap.md`, `docs/Lightweight server OS project details.md` | Source plan |

## 7. Change history

Newest first. One line per meaningful change.

- 2026-12-13: Added user guide `docs/HOW-TO.md` and `./board` launcher.
- 2026-12-13: Added mentor agent (`./learn`) and this project record.
- 2026-12-13: VM snapshots `clean-debian13` and `dev-access`; passwordless sudo on the VM.
- 2026-12-13: Dedicated SSH key `~/.ssh/infra_os_vm` + alias `infra-vm`; key installed on the VM.
- 2026-12-13: Bootstrap: plan docs, PM tool, infra-os skill, git repo, backlog seeded from roadmap.
