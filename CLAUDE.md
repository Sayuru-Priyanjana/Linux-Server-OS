# Infra-OS

Debian 13 based immutable server OS + k3s + modular platform stack. Plan: `docs/` (roadmap + project details).
Current focus: Phase 0 (Foundation) → Phase 1 (MVP).

**Every session: use the `infra-os` skill and run `python3 pm/pm.py brief` first.**

- PM: `pm/pm.py` (CLI + web board), data `pm/board.json`. Decisions: `docs/adr/`. Learning notes: `notes/`. VM scripts: `vm/`.
- Dev VM: `ssh infra-vm` (Debian 13, libvirt domain "Infra OS dev").
- Never store passwords/secrets in the repo.
