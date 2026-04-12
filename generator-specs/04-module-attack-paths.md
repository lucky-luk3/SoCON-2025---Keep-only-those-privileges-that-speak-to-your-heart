# 04 - Module: `attack_paths/` (Injection of 51 Attack Paths)

## Purpose

This package injects every attack path and misconfiguration on top of the baseline. Each category in `dataset-strategy/02-attack-paths-catalog.md` maps to one Python sub-module containing a set of injector functions.

Sources of truth:
- `dataset-strategy/02-attack-paths-catalog.md` -- 51 paths across 14 categories
- `dataset-strategy/03-misconfigurations-by-design.md` -- 18 misconfiguration categories (M01-M18)
- `dataset-strategy/05-convergent-paths-and-choke-points.md` -- 6 choke points, 7 multi-path admins

---

## Common Interface

Each attack path is a first-class object:

```python
@dataclass
class AttackPath:
    path_id: str          # "Kerberoast-SQL-to-DA"
    category: str         # "A" .. "N" (letter matches doc 02)
    difficulty: str       # "Common" | "Moderate" | "Advanced"
    hops: int
    description: str      # One-line narrative
    required_objects: list[str]   # Named objects that must already exist
    misconfig_refs: list[str]     # e.g. ["M01", "M13"]

    def inject(self, store: ObjectStore, sid_mgr: SIDManager) -> None:
        """Apply this path's ACEs, memberships, sessions, delegation."""
```

### `attack_paths/registry.py`

```python
class AttackPathRegistry:
    def register(self, path: AttackPath) -> None: ...
    def inject_all(self, store: ObjectStore, sid_mgr: SIDManager) -> None:
        """Inject all registered paths in dependency order."""
    def list_paths(self) -> list[AttackPath]: ...
    def get_by_id(self, path_id: str) -> AttackPath: ...
```

Dependency order matters for convergent paths -- e.g., choke-point paths in `convergent_paths.py` rely on objects created by earlier path modules.

---

## Category A -- `attack_paths/kerberoasting.py` (2 paths)

### A1 -- `Kerberoast-SQL-to-DA`
**Refs**: doc 02 § Category A path 1; M05, M13.
**Injects**:
- ACE: `j.patel` --[GenericAll]--> `svc_sqlserver_reporting`
- `svc_sqlserver_reporting.hasspn = True`, SPN `MSSQLSvc/SQL-COREBANK-01.MERIDIAN.LOCAL:1433`, `pwdneverexpires=True`, `supportedencryptiontypes = 0x4` (DES)
- Membership: `svc_sqlserver_reporting` in `GRP-Server-SQL-Admins`
- Local group: `GRP-Server-SQL-Admins` in Administrators on `SQL-COREBANK-01`
- Session: `m.chen-t1adm` on `SQL-COREBANK-01`
- Membership: `m.chen-t1adm` in `Domain Admins` (the core misconfig)

### A2 -- `Kerberoast-IIS-to-WebServer`
- `svc_iis_portal.hasspn=True`, SPN `HTTP/WEB-PORTAL-01.MERIDIAN.LOCAL`, `pwdneverexpires=True`
- ACE: `svc_iis_portal` --[GenericAll]--> `WEB-PORTAL-01`
- Local group: `svc_iis_portal` in Administrators on `WEB-PORTAL-01`
- Session: `r.nakamura-t1adm` on `WEB-PORTAL-01`
- ACE: `r.nakamura-t1adm` --[GenericWrite]--> `GRP-IT-Users`

---

## Category B -- `attack_paths/acl_abuse.py` (4 paths)

### B1 -- `Helpdesk-Resets-CFO-Password` (M03)
- ACE: `GRP-Helpdesk-L1` --[ForceChangePassword]--> `c.whitfield`
- ACE: `GRP-Helpdesk-L1` --[ForceChangePassword]--> `t.blackwell`
- ACE: `GRP-Helpdesk-L2` --[GenericAll]--> every user in `OU=Executives`
- Membership: `c.whitfield` in `GRP-Finance-Admins`
- ACE: `c.whitfield` --[GenericAll]--> `OU=Finance`

### B2 -- `SharePoint-WriteDACL-to-Tier0`
- Membership: `s.okafor` in `GRP-Marketing-Users`; nest `GRP-Marketing-Users` in `GRP-SharePoint-Contributors`
- ACE: `GRP-SharePoint-Contributors` --[WriteDacl]--> `GRP-SharePoint-Admins`
- ACE: `GRP-SharePoint-Admins` --[GenericAll]--> `APP-SHAREPOINT-01`
- Local group: `GRP-SharePoint-Admins` in Administrators on `APP-SHAREPOINT-01`
- Session: `d.kowalski-t1adm` on `APP-SHAREPOINT-01`
- ACE: `d.kowalski-t1adm` --[WriteDacl]--> `GRP-Tier0-Admins`

### B3 -- `Stale-TmpAccount-Owns-SQLAdmins` (M08)
- ACE: `tmp_migration2024` --[Owns]--> `GRP-Server-SQL-Admins`
- `tmp_migration2024.enabled=False`, `passwordnotreqd=True`, placed in `OU=Disabled Accounts`

### B4 -- `SecurityTeam-WriteOwner-AuditGPO-to-DA` (M06)
- ACE: `GRP-IT-Security` --[WriteOwner]--> `GPO-SEC-AuditPolicy`
- Link: `GPO-SEC-AuditPolicy` to `OU=Tier 0` (already baseline)
- ACE: `GRP-IT-Security` --[GenericWrite]--> `OU=Tier 2` (secondary for multi-path)

---

## Category C -- `attack_paths/delegation_abuse.py` (3 paths)

### C1 -- `FileServer-Unconstrained-Delegation` (M09)
- `FS-HQ-01.unconstraineddelegation=True`
- Baseline session of any admin on `FS-HQ-01` already captured

### C2 -- `Backup-Constrained-Delegation-to-DC` (M10)
- `svc_backup_agent.trustedtoauth=True`
- `svc_backup_agent.AllowedToDelegate = ["CIFS/DC-HQ-01.MERIDIAN.LOCAL"]`
- Membership: `svc_backup_agent` in `GRP-VPN-FullAccess` (human-like privilege)

### C3 -- `Developer-RBCD-PaymentServer`
- Membership: `e.singh` in `GRP-Dev-Users`
- ACE: `e.singh` --[GenericWrite]--> `APP-PAYMENT-01`
- Rely on `machineaccountquota=10` (already baseline misconfig M11)

---

## Category D -- `attack_paths/group_nesting.py` (2 paths)

### D1 -- `Operations-Deep-Nesting-to-BuiltinAdmin`
- Chain: `r.martinez` -> `GRP-Operations-Managers` -> `GRP-Branch-Admins` -> `GRP-Regional-Admins` -> `GRP-IT-Operations` -> `BUILTIN\Administrators`

### D2 -- `AppSupport-DBAccess-ITOps-Circular-Nesting`
- Create circular nesting: `GRP-App-Support` -> `GRP-Database-ReadAccess` -> `GRP-App-Support`
- ACE: `GRP-IT-Operations` --[GenericWrite]--> `GRP-App-Support`

---

## Category E -- `attack_paths/adcs.py` (2 paths)

### E1 -- `CertTemplate-ESC1-SAN-Abuse`
- Create certificate template objects under `CN=Configuration` (extension point in SharpHound: ADCS is v2-only via Certipy collection; generator emits compatible JSON extension)
- Vulnerable template grants `Enroll` to `GRP-IT-Users`, allows SAN, EnrolleeSuppliesSubject=True
- CA: `MIB-CA-01` publishes the template

### E2 -- `CertTemplate-ESC4-WriteDACL`
- ACE: `k.tanaka` --[WriteDacl]--> vulnerable certificate template `UserAuthenticationV2`
- Membership: `k.tanaka` in `GRP-Dev-Users`

*(Note: BloodHound CE represents ADCS via additional JSON files; if not used, these paths are skipped with a warning.)*

---

## Category F -- `attack_paths/session_harvesting.py` (2 paths)

### F1 -- `Workstation-Session-Hop-to-DA`
- Membership: `a.brooks` in `GRP-Workstation-Admins-HQ`
- Local group: `GRP-Workstation-Admins-HQ` in Administrators on `WKS-HQ-00142`
- Sessions on `WKS-HQ-00142`: `c.whitfield`, `j.morrison-t0adm`

### F2 -- `RDP-Branch-Lateral-to-SQL`
- RDP user: `p.nguyen` in RDP Users of `WKS-BR1-00073`
- Session: `m.cohen-t1adm` on `WKS-BR1-00073`
- Local group: `m.cohen-t1adm` in Administrators on `APP-BRANCHCORE-01`
- Session: `svc_corebank_prod`, `m.chen-t1adm` on `APP-BRANCHCORE-01`
- Membership: `svc_corebank_prod` in `GRP-Server-SQL-Admins`

---

## Category G -- `attack_paths/dcsync.py` (2 paths)

### G1 -- `Stale-ADConnect-DCSync`
- `svc_adconnect_old` ACEs on domain object: `GetChanges`, `GetChangesAll`
- `svc_adconnect_old.enabled=True`, `pwdneverexpires=True`, last logon 400 days ago

### G2 -- `Contractor-Group-Chain-to-DCSync`
- Nest `GRP-Vendor-IT-Support` into `GRP-AD-Monitoring`
- ACE: `GRP-AD-Monitoring` --[GenericAll]--> `GRP-Directory-Replication`
- ACEs: `GRP-Directory-Replication` --[GetChanges, GetChangesAll]--> domain

---

## Category H -- `attack_paths/gpo_abuse.py` (8 paths)

All from doc 02 § Category H and doc 03 § M15. Inject the ACEs from the M15 table:

| GPO | Principal | Right |
|---|---|---|
| `GPO-APP-SoftwareDeploy` | `GRP-Dev-Users` | `WriteDacl` |
| `GPO-APP-FinanceSoftware` | `GRP-Finance-Admins` | `GenericWrite` |
| `GPO-SEC-VPNConfig` | `ext_paloalto_mwilson` | `GenericWrite` |
| `GPO-SEC-PasswordPolicy` | `GRP-Helpdesk-L2` | `WriteOwner` |
| `GPO-SEC-WorkstationHardening` | `GRP-SCCM-Admins` | `GenericAll` |
| `GPO-SEC-DCLogonBanner` | `m.petrov` | `GenericWrite` |
| `GPO-Tier0-SoftwareDeployment` | `GRP-IT-Operations` | `GenericAll` (ITOps-GPO-Write-to-DC-OU) |
| `GPO-APP-BranchKiosk` | `b.rossi` | `Owns` (disabled contractor still owns GPO) |

Each injection mutates the target GPO's `Aces` array.

---

## Category I -- `attack_paths/trusts_sidhistory.py` (1 path)

### I1 -- `Legacy-SIDHistory-from-Migration`
- Assign `sidhistory` entry to a small set of legacy user accounts pointing to a decommissioned domain SID
- `HasSIDHistory` relationship on user objects

---

## Category J -- `attack_paths/laps_abuse.py` (1 path)

### J1 -- `Helpdesk-LAPS-Read-on-Servers`
- ACE: `GRP-Helpdesk-L1` --[ReadLAPSPassword]--> each production server
- Precondition: servers need `haslaps=True` (override `LAPS_DEPLOYED_ON.servers`); generator flips `haslaps=True` on target servers only

---

## Category K -- `attack_paths/shadow_admins.py` (2 paths)

### K1 -- `WriteAccountRestrictions-Shadow-Admin`
- ACE: `GRP-HR-Managers` --[WriteAccountRestrictions]--> users in `OU=IT Department` (M16)

### K2 -- `PKI-Shadow-Credentials-on-DC`
- ACE: `GRP-PKI-Operators` --[AddKeyCredentialLink]--> `DC-HQ-01`, `DC-HQ-02`

---

## Category L -- `attack_paths/object_control.py` (11 paths)

Maps doc 02 § Category L.

| Path ID | Injection Summary |
|---|---|
| `HR-Manager-Controls-IT-Users` | `n.williams` --[GenericAll]--> users in `OU=IT Department` |
| `AppManager-Controls-AllAppServers` | `t.garcia` in `GRP-App-Owners`; `GRP-App-Owners` --[GenericAll]--> all APP-* servers |
| `ITOps-Controls-Support-and-Backup-Groups` (M17) | `GRP-IT-Operations` --[GenericWrite]--> `GRP-App-Support`, `GRP-Database-ReadAccess`, `GRP-Backup-Operators` |
| `DBA-Groups-Reset-BusinessUser-Passwords` (M01) | `GRP-Oracle-Admins` --[ForceChangePassword]--> users in `OU=Finance`; `GRP-Server-SQL-Admins` --[ForceChangePassword]--> users in `OU=Human Resources` |
| `HR-Liaison-RBCD-on-HRServers` | RBCD wiring on HR servers for `GRP-HR-IT-Liaison` |
| `BranchManager-Resets-ATM-ServiceAccount` | `g.thompson` in `GRP-Branch-Managers-BR1`; `GRP-Branch-Managers-BR1` --[ForceChangePassword]--> `svc_branch_atm` |
| `Finance-GenericWrite-PayrollServer` | `v.hernandez` --[GenericWrite]--> `APP-PAYROLL-01` |
| `Marketing-GenericAll-WebMarketing` (M02) | `GRP-Marketing-Users` --[GenericAll]--> `WEB-MARKETING-01` |
| `ITDirector-Owns-Contractors-and-SVCs` (M17) | `j.morrison` --[Owns]--> `ext_accenture_rsingh`, `ext_accenture_plee`, `ext_cognizant_agarwal`, `tmp_migration2024`, `svc_adconnect_old` |
| `Developer-Owns-PromotedProdServer` (M17) | `h.yamamoto` --[Owns]--> `DVLP-COREBANK-01`, `DVLP-COREBANK-02`, `APP-STAGING-01`, `APP-PAYMENT-01` |
| `Contractor-Owns-Kiosk-GPO` (M08) | `b.rossi` --[Owns]--> `GPO-APP-BranchKiosk` |

---

## Category M -- `attack_paths/service_account_blast.py` (3 paths)

### M-1 -- `SCCM-PushAccount-GenericAll-Servers` (M18)
- ACE: `svc_sccm_push` --[GenericAll]--> every workstation AND every server

### M-2 -- `Splunk-Contractor-to-Monitoring-Infra`
- Local group: `ext_splunk_jdoe` in Administrators on `MGMT-SIEM-01`
- Sessions: `svc_monitoring_prod` on `MGMT-SIEM-01`
- Membership: `svc_monitoring_prod` in `GRP-Helpdesk-L2` (M05)

### M-3 -- `NetworkVendor-Writes-VPNConfigGPO`
- Already covered in Category H (same entry). This module leaves a cross-reference marker.

---

## Category N -- `attack_paths/convergent_paths.py` (9 paths)

These implement the choke points described in `dataset-strategy/05`.

### N1 -- Oracle-Admins-Control-DBA-Admin (Choke 1-ENTRY C)
- ACE: `GRP-Oracle-Admins` --[GenericAll]--> `m.chen-t1adm`

### N2 -- IT-Security-WriteDACL-on-SQL-Admins (Choke 2-ENTRY C)
- ACE: `GRP-IT-Security` --[WriteDacl]--> `GRP-Server-SQL-Admins`

### N3 -- AppManager-to-PaymentServer (Choke 3-ENTRY C)
- Already covered in Category L (`AppManager-Controls-AllAppServers`); verifies `t.garcia -[GenericAll]-> APP-PAYMENT-01` is emitted

### N4 -- SCCM-to-Monitoring-Server (Choke 4-ENTRY B)
- ACE: `svc_sccm_push` --[GenericAll]--> `MGMT-SIEM-01` (subset of M-1 emitted explicitly)

### N5 -- ITOps-to-Monitoring-via-Backup (Choke 4-ENTRY C)
- ACE: `GRP-IT-Operations` --[GenericAll]--> `GRP-Backup-Operators`
- Local group: `GRP-Backup-Operators` in Administrators on `MGMT-SYSLOG-01`
- Sessions: `svc_monitoring_prod` on `MGMT-SYSLOG-01`

### N6 -- SCCM-Admin-to-MeetingRoom (Choke 5-ENTRY B)
- Already covered by GPO abuse path (`SCCM-Admins-FullControl-HardeningGPO`)

### N7 -- Helpdesk-LAPS-to-MeetingRoom (Choke 5-ENTRY C)
- ACE: `GRP-Helpdesk-L1` --[ReadLAPSPassword]--> workstations including `WKS-HQ-00142`
- `WKS-HQ-00142.haslaps=True`

### N8 -- ITOps-Indirect-to-HardeningGPO (Choke 6-ENTRY B)
- Membership: `d.kowalski-t1adm` in `GRP-Backup-Operators`
- ACE: `d.kowalski-t1adm` --[GenericWrite]--> `GPO-SEC-WorkstationHardening`

### N9 -- Security-ReadLAPS-on-Servers
- ACE: `GRP-IT-Security` --[ReadLAPSPassword]--> servers (supplements J1)

---

## Misconfiguration Injection (M01-M18)

All 18 misconfiguration categories from `dataset-strategy/03-misconfigurations-by-design.md` are satisfied by the above path injections. A helper in `registry.py` maps each `M##` to the `AttackPath.misconfig_refs` so that the stats reporter can confirm full coverage:

| Misconfig | Satisfied by |
|---|---|
| M01 DBA resets business users | Category L (DBA-Groups-Reset-BusinessUser-Passwords) |
| M02 Marketing server admin | Category L (Marketing-GenericAll-WebMarketing) |
| M03 Helpdesk over execs | Category B (Helpdesk-Resets-CFO-Password) |
| M04 External contractors in internal IT groups | Baseline memberships + Category G |
| M05 Service account with human privileges | Category A, M-2, C2, G1 |
| M06 IT Security excessive write | Category B (B4), N9 |
| M07 Branch ops with server-tier access | Category L (BranchManager-Resets-ATM), D1 |
| M08 Stale accounts with active rights | B3, L (Contractor-Owns-Kiosk-GPO), baseline stale setup |
| M09 Unconstrained on non-DC | C1 |
| M10 Constrained to sensitive | C2 |
| M11 MachineAccountQuota = 10 | Domain baseline |
| M12 AdminCount orphans | Baseline flag on `m.petrov`, `svc_exchange_old`, `r.nakamura-t1adm` |
| M13 Weak password config | A1, A2, C2, baseline policy |
| M14 ACL protection gaps | `IsACLProtected=False` on target objects |
| M15 GPO write over-delegation | Category H (8 paths) |
| M16 HR over-delegation | K1 |
| M17 Ownership never transferred | Category L (ITDirector-Owns, Developer-Owns, ITOps-Controls) |
| M18 Service account blast radius | M-1, M-2, C2 |

---

## Injection Order

```
1. laps_abuse.py         # flips haslaps on target servers first
2. kerberoasting.py      # sets SPNs and flags
3. delegation_abuse.py   # sets delegation flags
4. dcsync.py             # replication rights on domain
5. acl_abuse.py          # ACL foundation
6. group_nesting.py      # deep / circular memberships
7. session_harvesting.py # adds sessions and RDP
8. gpo_abuse.py          # GPO ACEs
9. shadow_admins.py      # shadow-admin ACEs
10. object_control.py    # object-control ACEs
11. service_account_blast.py # blast-radius ACEs
12. adcs.py              # ADCS if enabled
13. trusts_sidhistory.py # SID history
14. convergent_paths.py  # choke points (last -- depends on above objects)
```

---

## Cross-References

- Path catalog: `dataset-strategy/02-attack-paths-catalog.md`
- Misconfigurations: `dataset-strategy/03-misconfigurations-by-design.md`
- Choke points and multi-path users: `dataset-strategy/05-convergent-paths-and-choke-points.md`
- Named objects the paths depend on: `dataset-strategy/00-overview.md` § Named Objects Quick Reference
