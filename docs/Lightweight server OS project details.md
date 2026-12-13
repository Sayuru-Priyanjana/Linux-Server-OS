# Lightweight server OS project details

Dec 13, 2026 · @DevOps Team

## Overview

The project is a Debian-based, immutable server OS that ships with k3s and a lightweight, modular platform stack: orchestration, CI/CD, monitoring, security, ingress and disaster recovery, ready after one install.

**The problem:** Kubernetes itself is not the main resource cost. The platform tools teams add on top (monitoring, logging, CI, service mesh, secrets) often use more CPU and RAM than the applications they support. Small on-prem and edge teams also spend most of their effort on day-2 work: upgrades, certificates, backups and patching.

**The approach:** a minimal, hardened OS plus a small set of efficient default modules, each behind a capability contract. Users get a working platform on modest hardware, and can add their own tools or replace any built-in service through the same module system.

**Target environments:** on-prem data centres, edge and branch sites, and air-gapped networks.

## Goals and non-goals

**Goals**

1. **Lightweight:** OS + k3s + core modules run idle within a published RAM and disk budget.
2. **Safe:** immutable root, hardened defaults, signed images and modules.
3. **Reliable:** atomic upgrades with automatic rollback; backups that are restore-tested.
4. **Easy:** blank server to working cluster in under an hour, including offline.
5. **Modular and expandable:** every capability is a replaceable module; new capabilities plug in without core changes.
6. **Scalable:** the same system runs a single node, an HA cluster and a fleet of clusters.

**Non-goals**

- A general-purpose desktop or workstation OS
- Running workloads outside Kubernetes as a first-class use case
- Supporting every Kubernetes distribution (k3s first; RKE2 only if needed later)
- Writing our own version of every tool from the start

## Architecture

&#91;embedded content: system architecture · 5 layers\]

The module framework is the centre of the design: modules above it can be added or replaced freely, while the OS and k3s below it stay small, signed and tested together. The CLI and web console manage every layer through the same cluster API.

## OS layer

The OS is a minimal, read-only Debian 13 (Trixie) image that is replaced as a whole on update, never changed package by package on the server.

| Area | Design |
| --- | --- |
| Base | Debian 13 minimal; only kernel, systemd, container runtime (containerd), networking and the node agent |
| Root filesystem | Read-only; writable `/var` and `/etc` overlay for node-specific config |
| Updates | Image-based A/B partitions (RAUC or OSTree); new image boots, health check passes or the node rolls back automatically |
| Extensions | Drivers and extra host tools added as signed system extensions (systemd-sysext), not `apt install` |
| Hardening | CIS-style defaults: SSH keys only, host firewall (nftables), auditd, AppArmor, kernel sysctl hardening, no unused services |
| Images | ISO for bare metal; qcow2/VMDK/OVA for KVM, Proxmox and VMware; x86\_64 first, ARM64 later |
| Config | Declarative node config file applied at first boot (hostname, network, role, cluster token) |

## Kubernetes layer

k3s is the only Kubernetes distribution at first, shipped inside the OS image and configured at install so the cluster is usable immediately.

- **Single node:** k3s server with SQLite or embedded etcd, for edge and small sites
- **HA cluster:** 3 server nodes with embedded etcd; workers join with one command
- **Defaults removed or replaced:** k3s's bundled Traefik and service load balancer are managed as platform modules instead, so they can be swapped
- **Networking:** Flannel by default; Cilium as an optional module for network policy and observability
- **Storage:** local-path for single node; Longhorn (or another CSI driver) as a module for replicated volumes
- **Upgrades:** k3s version tied to the OS image release, upgraded node by node with drain, health check and rollback
- **Scaling path:** single node → HA cluster → many clusters managed as a fleet, using the same modules at every stage

## Module framework

Every platform service is a module that implements a capability contract; the rest of the system talks only to the contract, never to a specific tool. This is what makes the platform changeable and expandable.

**Capabilities (first set):** `metrics`, `logs`, `ingress`, `tls`, `gitops`, `ci`, `backup`, `secrets`, `policy`, `storage`.

**A capability contract defines:**

- The API or endpoints other modules use (for example, a Prometheus-compatible query endpoint for `metrics`)
- Configuration the platform passes in (storage class, retention, endpoints)
- Health checks and readiness signals
- Data export and import, so a backend can be replaced

**A module manifest declares:**

```yaml
name: victoria-metrics
version: 1.4.0
provides: [capability/metrics]
conflicts: [capability/metrics]
requires: [capability/storage]
resources: { cpu: 200m, memory: 256Mi }
hooks: { preUpgrade: snapshot, postInstall: verify }
```

**Adapters** wrap existing tools (Prometheus, GitLab Runner, Vault and others) so they satisfy the same contract as our default modules. Modules and capabilities are stored in the cluster as CRDs, managed by an operator, and packaged as signed OCI artifacts.

## Core modules

The default stack uses proven lightweight tools first; our own tools replace them later only where measurements show a clear gain.

| Capability | Default module | Common alternatives (via adapter) |
| --- | --- | --- |
| Metrics | VictoriaMetrics (single binary) | Prometheus, Thanos |
| Logs | Fluent Bit + VictoriaLogs | Loki, Elasticsearch/OpenSearch |
| Dashboards and alerts | Grafana + vmalert | Prometheus Alertmanager |
| Ingress | Gateway API with Traefik | Envoy Gateway, HAProxy |
| TLS certificates | cert-manager | External PKI |
| GitOps | Flux | Argo CD |
| CI | Lightweight runner (e.g. Woodpecker or Gitea Actions runner) | GitLab Runner, Jenkins agents |
| Backup | k3s etcd snapshots + Velero | Kasten, Restic scripts |
| Secrets | Sealed Secrets / External Secrets | Vault, OpenBao |
| Policy | Kyverno | OPA Gatekeeper |
| Runtime security | Falco (optional) | Tetragon |
| Image scanning | Trivy | Grype |
| Storage | local-path | Longhorn, Ceph (Rook), NFS CSI |

## Package manager concept

One package manager handles every platform module, built-in or external; trust tiers, not separate tools, tell them apart. The detailed design will be written separately.

**Two layers, managed differently:**

- **OS layer** (kernel, k3s, node agent): updated only as whole signed images
- **Platform modules** (every service in the cluster): managed by the package manager

**Trust tiers:**

| Tier | Source | Guarantee |
| --- | --- | --- |
| Core | Our own modules | Signed, tested together with each release |
| Certified | Third-party tools wrapped with adapters | Tested against the capability contract |
| Community / custom | Any module or Helm chart a user brings | Installs with a warning; no compatibility promise |

**Replace flow** (for example, swapping the metrics backend):

1. Check dependencies and the resource budget before starting
2. Install the new module beside the old one
3. Migrate or bridge data where possible; warn clearly where not
4. Switch the capability to the new module and run health checks
5. Keep the old module for rollback until the user confirms

Modules come from OCI registries, including a private registry or an offline mirror for air-gapped sites.

## Disaster recovery layer

DR is built into the platform as its own layer, covering every level from a single node to a whole site, and every backup is proven by a tested restore.

| Level | What is protected | How |
| --- | --- | --- |
| Node | OS and k3s binaries | A/B image rollback; rebuild a node from the image and rejoin |
| Cluster state | etcd / datastore | Scheduled k3s snapshots, copied off the node |
| Workloads | Kubernetes resources and persistent volumes | Velero-style backup with volume snapshots or file-level copy |
| Platform | Module config, certificates, secrets | Included in cluster backup; secrets encrypted |
| Site | Whole cluster | Replication to a second site or S3-compatible storage (e.g. MinIO); standby cluster |

**Policy as config:** each application declares its RPO (how much data it can lose) and RTO (how fast it must be back). The DR operator schedules backups to meet them and alerts when it cannot.

**Restore testing:** the platform regularly restores backups into a sandbox namespace or cluster, checks the result and writes a report. An untested backup counts as failed.

**Commands:** `backup now`, `backup list`, `restore <backup>` (whole cluster or one app), `dr failover`, `dr failback`.

## Security model

Security is on by default at every layer, so a fresh install is already hardened without extra setup.

- **Supply chain:** reproducible image builds, signed OS images and modules (cosign), SBOM published per release; nodes refuse unsigned images
- **Host:** read-only root, minimal packages, SSH keys only, host firewall, AppArmor, auditd, secure boot where hardware allows
- **Cluster:** CIS Kubernetes benchmark defaults, Pod Security Standards (restricted by default), default-deny network policies for platform namespaces
- **Secrets:** encrypted at rest in etcd; external secret stores via the `secrets` capability
- **Policy:** Kyverno rules for image sources, resource limits and privileged pods
- **Access:** RBAC for CLI and console; SSO via OIDC/LDAP
- **Vulnerabilities:** Trivy scans of images and modules; a defined process to ship patched OS images and modules quickly
- **Audit:** API server audit logs and host audit logs shipped through the `logs` capability

## Management interface

A single CLI does everything first; a web console is added on top of the same API, and both work with GitOps because all state lives in the cluster as CRDs.

| Command group | Examples |
| --- | --- |
| Install | `install --mode single`, `install --mode ha`, `install --offline bundle.tar` |
| Nodes | `node add`, `node drain`, `node remove`, `node rebuild` |
| Status | `status`, `health`, `footprint` (resource use per module) |
| Upgrade | `upgrade plan`, `upgrade apply`, `upgrade rollback` |
| Modules | `module list`, `module install`, `module replace`, `module remove` |
| Backup / DR | `backup now`, `restore`, `dr test`, `dr failover` |

The web console shows cluster health, nodes, modules and their resource use, alerts, backups and upgrades, with the same RBAC as the CLI.

## Footprint targets and reference hardware

The footprint budget is a release rule: a build that exceeds it does not ship. The targets below are starting proposals to confirm with real measurements.

| Profile | Contents | Idle RAM target | Disk target | Reference hardware |
| --- | --- | --- | --- | --- |
| Edge | OS + k3s + metrics/logs agent + backup | ≤ 1 GB | ≤ 8 GB | 2 vCPU, 4 GB RAM |
| Standard | Edge + ingress, TLS, GitOps, dashboards, policy | ≤ 1.5 GB | ≤ 20 GB | 4 vCPU, 8 GB RAM |
| Full platform | Standard + CI runner, secrets, runtime security, replicated storage | ≤ 3 GB | ≤ 40 GB | 8 vCPU, 16 GB RAM per node |

Other targets: offline install to a working cluster in ≤ 60 minutes (goal 30), upgrade with automatic rollback succeeding ≥ 99% in CI, and every release restore-tested.

## Open questions

- [ ] A/B partitions with RAUC, or OSTree, for image updates?
- [ ] Flux or Argo CD as the default GitOps module?
- [ ] Which CI runner as the lightweight default?
- [ ] Should the module framework wrap Helm charts, or use its own package format on OCI?
- [ ] Which capabilities need data migration on replace, and which only a switch?
- [ ] What is the minimum supported hardware for the Edge profile?
- [ ] Project name and open-source licence for the core
