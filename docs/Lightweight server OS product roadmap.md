# Lightweight server OS product roadmap

Dec 13, 2026 · @DevOps Team

## Vision and guiding principles

We will build a Debian-based, immutable server OS with k3s and a lightweight, modular platform stack. It gives on-prem and edge teams full platform capability (deploy, monitor, secure, recover) on modest hardware, and lets them add or replace any service through modules.

**Target users:** on-prem, edge and air-gapped environments where heavy Kubernetes platforms are too costly to run.

**Principles every decision is checked against:**

1. **Lightweight:** every release meets a published idle RAM and disk budget, tested in CI.
2. **Safe:** immutable OS, hardened by default, signed images and modules.
3. **Reliable:** every upgrade can roll back automatically; every backup is restore-tested.
4. **Easy:** blank server to a working cluster in under an hour, offline.
5. **Modular:** each platform capability sits behind a contract, so modules can be swapped or added without changing the core.
6. **Expandable:** new capabilities and new modules plug in without redesigning what exists.

## Roadmap at a glance

&#91;embedded content: roadmap · 6 phases, 5 gates\]

Each diamond is a gate: the next phase starts only when the criteria under it are met. Phase 1 (MVP) is the current focus.

## Phase 0: Foundation

Phase 0 locks the decisions that are expensive to change later, before any feature work starts.

- [ ] Choose 2–3 pilot environments to test on (real servers, real workloads)
- [ ] Fix the base: Debian 13 (Trixie), k3s only, x86\_64 first (ARM64 later)
- [ ] Choose the immutable update method (A/B partitions with RAUC, or OSTree) and prove it on one VM
- [ ] Write the capability contracts: metrics, logs, ingress, GitOps, backup/DR, secrets, policy
- [ ] Set the footprint budget (target: OS + k3s + core modules idle ≤ 1.5 GB RAM, single node)
- [ ] Set up the build pipeline: reproducible images, image signing (cosign), CI test lab on VMs

**Exit gate:** pilot environments chosen, architecture decisions written down, a signed bootable image builds in CI.

## Phase 1: MVP

The MVP proves that a small team can install a lightweight, production-ready k3s platform offline in under an hour, upgrade it safely and recover it after a failure.

| Workstream | Deliverables |
| --- | --- |
| OS image | Minimal Debian 13, read-only root, A/B updates with automatic rollback, CIS-style hardening, ISO + VM images (VMware, Proxmox, KVM) |
| Kubernetes | k3s pre-configured; single-node and 3-node HA (embedded etcd); one-command worker join |
| CLI | `install`, `status`, `upgrade`, `backup`, `restore`, `node add` |
| Core modules | Monitoring + logs (e.g. VictoriaMetrics, Fluent Bit, Grafana), ingress + TLS (Gateway API, Traefik, cert-manager), GitOps (Flux or Argo CD), all behind capability contracts |
| Backup / DR v1 | Scheduled etcd snapshots, volume backup to S3/MinIO, one-command restore |
| Air-gap | Offline install bundle and local image registry |
| Quality | Footprint tuning, upgrade and restore tests in CI, documentation |
| Pilots | Deploy on the pilot environments, collect feedback, fix issues |

**Out of scope:** package manager, module swapping, own custom tools, web UI, multi-cluster, RKE2.

**Exit gate:** pilots running real workloads; footprint, install-time, upgrade and restore targets met (see Phase gates).

## Phase 2: Stable v1.0

Phase 2 turns the MVP into a stable release that teams can run in production with confidence.

- **Web console v1:** cluster status, nodes, modules, alerts, backups, upgrades
- **DR v2:** RPO/RTO policies per app, automated restore tests with reports
- **Access control:** SSO (OIDC/LDAP) and RBAC for the console and CLI
- **Security:** CIS benchmark report, SBOM per release, a defined CVE patch process
- **Release process:** stable and long-term-support channels, signed releases, release notes, upgrade path tested from every supported version

**Exit gate:** v1.0 released and running in production on the pilot environments.

## Phase 3: Module ecosystem and package manager

Phase 3 opens the platform so users can add their own tools and replace built-in services without breaking the core. The package manager design will be detailed separately; this phase delivers its first version.

- **Package manager v1:** one tool for all platform modules, built on OCI registries; modules and capabilities stored in the cluster as CRDs
- **Capability model:** modules declare `provides`, `requires`, `conflicts` and a resource budget; install is refused if the budget or dependencies fail
- **Trust tiers:** Core (ours, signed), Certified (third-party tools we test and wrap), Community/custom (any Helm chart, with a warning)
- **Replace flow:** install side by side, migrate or bridge data, switch the capability, health-check, keep the old module for rollback
- **Certified adapters, first set:** Prometheus, Loki, GitLab Runner, Vault, Envoy Gateway, Velero
- **Private registry and air-gap mirror** for modules
- **Module SDK and docs** so others can build modules

**Exit gate:** a built-in service replaced in a running cluster with no downtime beyond its documented window.

## Phase 4: Fleet and multi-site

Phase 4 lets one team run many clusters and sites from one place.

- **Fleet management:** register many clusters, group by site or environment, roll out OS, k3s and module upgrades in waves with automatic halt on failure
- **Multi-site DR:** cross-site backup replication, standby cluster, guided failover and failback
- **Edge mode:** low-bandwidth sync, delayed updates, ARM64 images for small devices
- **Compliance:** audit logs, policy reports (Kyverno), evidence export for auditors
- **Optional RKE2 profile** for environments with strict compliance needs

**Exit gate:** 10+ clusters or sites managed from one console.

## Phase 5: Own lightweight tools

Phase 5 replaces third-party defaults with our own lighter tools only where the data from earlier phases shows a clear win in footprint or usability.

- **Pick targets from data:** measure which default modules use the most RAM and CPU across running clusters
- **Build our own module** behind the same capability contract (likely first candidates: a combined metrics + logs agent, a lightweight CI runner, a simple secrets service)
- **Keep the adapters:** users can always switch back to the standard tool
- **AI-assisted operations (optional):** alert summaries, upgrade risk checks, runbook suggestions

**Exit gate:** each custom tool beats the default it replaces on the published footprint benchmark, with no loss of features users rely on.

## Key risks and mitigations

Scope creep and maintenance load are the two biggest risks; most mitigations below are about saying no early.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Scope creep ("all the things") | MVP never finishes | Fixed MVP scope; new ideas go to a later phase |
| Maintenance load (k8s releases \~3 per year, CVEs in every module) | Team stuck patching, no new features | Small curated module set; automated upgrade tests |
| Footprint grows release by release | Core promise broken | Footprint budget tested in CI; a release that breaks it does not ship |
| Building own tools too early | Large effort, low trust | Own tools only in Phase 5, only where data shows a win |
| Upgrade or restore failure | Data loss, downtime | A/B rollback, restore tests in CI and on pilots, staged rollouts |
| Module conflicts after users swap services | Broken clusters | Capability contracts, dependency and budget checks, rollback on failed health check |

## Phase gates and KPIs

Each phase ends only when its gate is met; these KPIs are tracked from the MVP onward. Targets are starting proposals to confirm in Phase 0.

| KPI | Target | Tracked from |
| --- | --- | --- |
| Idle footprint (OS + k3s + core modules, single node) | ≤ 1.5 GB RAM | Phase 1 |
| Offline install time, blank server to working cluster | ≤ 60 min (goal 30) | Phase 1 |
| Upgrade success rate with automatic rollback on failure | ≥ 99% in CI | Phase 1 |
| Restore from backup, tested | Every release; documented RTO | Phase 1 |
| Critical CVE patch time | ≤ 7 days | Phase 2 |
| Successful module swaps without rollback | ≥ 95% in CI | Phase 3 |
| Clusters managed from one console | 10+ | Phase 4 |
