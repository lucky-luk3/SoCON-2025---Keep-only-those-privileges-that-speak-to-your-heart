# 03 - Misconfigurations by Design

This document catalogs every intentional misconfiguration in the dataset. Each misconfiguration is designed to be **detectable by name and context** -- a defender reading the SharpHound data should be able to spot these anomalies by asking "does this permission make sense given the names involved?"

---

## Naming-Detectable Misconfigurations

These are misconfigurations where the **name of the principal and the name of the target** immediately reveal the problem.

### M01 - Database Admins Resetting User Passwords

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-Oracle-Admins` | `ForceChangePassword` | Users in `OU=Finance` | Database admins should manage databases, not reset business user passwords |
| `GRP-Server-SQL-Admins` | `ForceChangePassword` | Users in `OU=Human Resources` | SQL server admins have no business resetting HR staff passwords |

**How it happened**: When the Oracle team needed to reset the password of the `svc_oracle_finance` service account (in OU=Finance), IT granted ForceChangePassword on the entire Finance OU instead of just the service account.

---

### M02 - Marketing Group with Server Admin Rights

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-Marketing-Users` | `GenericAll` | `WEB-MARKETING-01` | Marketing users should access the web app, not administer the server |

**How it happened**: Marketing demanded "full access" to their website. A junior admin interpreted this as GenericAll on the server instead of application-level access.

---

### M03 - Helpdesk with Rights Over Executive Accounts

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-Helpdesk-L1` | `ForceChangePassword` | `c.whitfield` (CFO) | L1 helpdesk should not reset C-suite passwords |
| `GRP-Helpdesk-L1` | `ForceChangePassword` | `t.blackwell` (CEO) | CEO password resets should require board approval / physical verification |
| `GRP-Helpdesk-L2` | `GenericAll` | Users in `OU=Executives` | Full control over executive accounts is excessive |

**How it happened**: Helpdesk password reset rights were delegated at the domain level instead of scoped to non-privileged OUs.

---

### M04 - External Contractors in Internal IT Groups

| Principal | Membership | Why It's Wrong |
|---|---|---|
| `ext_accenture_rsingh` | `GRP-Vendor-IT-Support` --> `GRP-AD-Monitoring` | External vendor has AD monitoring access |
| `ext_cognizant_agarwal` | `GRP-Vendor-Dev` --> `GRP-Dev-Users` --> `GRP-SharePoint-Contributors` | Contractor chains into SharePoint admin path |
| `ext_infosys_kumar` | `GRP-Vendor-IT-Support` | External contractor with IT support rights that were never revoked (contract ended 6 months ago) |

**How it happened**: Vendor onboarding process adds users to a vendor group, but vendor groups are nested into internal groups for convenience. No one reviews these memberships when contracts end.

---

### M05 - Service Account with Human-Like Privileges

| Account | Issue | Why It's Wrong |
|---|---|---|
| `svc_backup_agent` | `MemberOf: GRP-VPN-FullAccess` | A backup service doesn't need VPN access |
| `svc_monitoring_prod` | `MemberOf: GRP-Helpdesk-L2` | A monitoring agent in the helpdesk group can reset passwords |
| `svc_adconnect_old` | `DCSync rights + Enabled + PasswordNeverExpires` | Decommissioned but fully functional DA-equivalent account |
| `svc_sqlserver_reporting` | `MemberOf: GRP-IT-Users` | Service account in a broad human-users group |

**How it happened**: Service accounts are created ad-hoc by different teams. Some copy the group memberships of the admin who creates them. Others accumulate permissions over time.

---

### M06 - IT Security Team with Excessive Write Access

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-IT-Security` | `WriteOwner` | `GPO-SEC-AuditPolicy` | Security team should read audit config, not own/modify GPOs linked to Tier 0 |
| `GRP-IT-Security` | `GenericWrite` | `OU=Tier 2` | Security analysts don't need write access to workstation OUs |

**How it happened**: The security team argued they needed the ability to "quickly adjust audit policies." Management approved without understanding that WriteOwner on a GPO linked to DCs is equivalent to DA.

---

### M07 - Branch Operations with Server-Tier Access

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-Branch-Admins` | `AdminTo` | `APP-BRANCHCORE-01` | Branch office managers don't need local admin on the core banking server |
| `GRP-ATM-Management` | `GenericAll` | Computers in `OU=Kiosk Terminals` | ATM managers administering kiosk computers crosses boundaries |

**How it happened**: Branch and ATM management staff needed to "restart services" and "clear printer queues." Instead of a targeted delegation, full admin was granted.

---

## Structural / Configuration Misconfigurations

These are not about "wrong group on wrong object" but systemic AD configuration weaknesses.

### M08 - Stale and Disabled Accounts with Active Rights

| Account | Status | Residual Rights |
|---|---|---|
| `tmp_migration2024` | Disabled, `OU=Disabled Accounts` | Owns `GRP-Server-SQL-Admins` |
| `b.rossi` (former contractor) | Disabled, `OU=Disabled Accounts` | Owns `GPO-APP-BranchKiosk` |
| `ext_infosys_kumar` | Enabled (should be disabled) | `MemberOf: GRP-Vendor-IT-Support` |
| `d.park` (former DBA) | Disabled, `OU=Disabled Accounts` | `MemberOf: GRP-Oracle-Admins` (not removed) |
| `svc_adconnect_old` | Enabled, last logon > 1 year | `GetChanges + GetChangesAll` on domain |

**Why it matters**: Disabled accounts can be re-enabled via helpdesk password reset paths. Group memberships on disabled accounts still count for ACL evaluation in some scenarios. Ownership persists regardless of account status.

---

### M09 - Unconstrained Delegation on Non-DC Servers

| Computer | Delegation | Why It's Wrong |
|---|---|---|
| `FS-HQ-01` | `UnconstrainedDelegation=true` | File server captures TGTs of every authenticating user |
| `APP-LEGACY-01` | `UnconstrainedDelegation=true` | Legacy app server from 2011, no one knows what it does |

**Why it matters**: Any admin session on these servers can be captured for privilege escalation.

---

### M10 - Constrained Delegation to Sensitive Services

| Account | Delegation Target | Why It's Wrong |
|---|---|---|
| `svc_backup_agent` | `CIFS/DC-HQ-01.MERIDIAN.LOCAL` | Backup account can impersonate any user to DC file system |
| `svc_sqlserver_reporting` | `MSSQLSvc/SQL-COREBANK-01` | Reporting service can impersonate any user to core banking SQL |

---

### M11 - Machine Account Quota Not Zero

| Setting | Value | Why It's Wrong |
|---|---|---|
| `ms-DS-MachineAccountQuota` | 10 (default) | Any authenticated user can create 10 computer objects, enabling RBCD attacks |

---

### M12 - AdminCount Orphans

| Account | `adminCount` | Member of Protected Group? | Issue |
|---|---|---|---|
| `m.petrov` | `1` | No | Was removed from DA but adminCount was never cleared |
| `svc_exchange_old` | `1` | No | Former Exchange admin, decommissioned |
| `r.nakamura-t1adm` | `1` | No | Was temporarily in Account Operators |

**Why it matters**: `adminCount=1` means AdminSDHolder has modified the ACL. These accounts have inherited permissions stripped, which can cause unexpected access denied errors or, conversely, can indicate a formerly highly privileged account worth targeting.

---

### M13 - Password Configuration Weaknesses

| Account / Setting | Issue |
|---|---|
| `svc_oracle_backup` | `PasswordNeverExpires=true`, `PasswordNotRequired=false`, weak password |
| `svc_iis_portal` | `PasswordNeverExpires=true`, has SPN (Kerberoastable) |
| `svc_sqlserver_reporting` | `PasswordNeverExpires=true`, has SPN, `DES-only encryption` |
| `tmp_migration2024` | `PasswordNotRequired=true` (empty password allowed) |
| Domain policy | `minPwdLength=8` (low for 2024+) |
| KRBTGT | Not rotated in 2+ years |

---

### M14 - ACL Protection Gaps

| Object | `IsACLProtected` | Issue |
|---|---|---|
| `GRP-Server-SQL-Admins` | `false` | Inherits ACLs from parent, which has over-delegated rights |
| `OU=Tier 0` | `false` | Should block inheritance to prevent parent-level delegations leaking into Tier 0 |
| `Domain Admins` | `true` | Correct (but included for contrast) |

---

## Misconfiguration Heat Map

Mapping how misconfigurations compound across the environment:

```
                    +-----------------------+
                    |    Domain Admins      |
                    +-----------+-----------+
                                |
            +-------------------+-------------------+
            |                                       |
  +---------+---------+               +-------------+------------+
  | svc_adconnect_old |               | m.chen-t1adm             |
  | (DCSync, stale)   |               | (T1 in DA, M08+A1)      |
  +-------------------+               +-------------+------------+
                                                    |
                                      +-------------+------------+
                                      | SQL-COREBANK-01          |
                                      | (session harvesting)     |
                                      +-------------+------------+
                                                    |
                                      +-------------+------------+
                                      | GRP-Server-SQL-Admins    |
                                      | (owned by tmp_migration) |
                                      +-------------+------------+
                                                    |
                          +-------------------------+-------------------------+
                          |                                                   |
              +-----------+-----------+                         +-------------+-----------+
              | svc_sqlserver_reporting|                         | GRP-Oracle-Admins       |
              | (Kerberoastable)       |                         | (ForceChangePwd Finance)|
              +------------------------+                        +---------------------------+
```

---

### M15 - GPO Write Rights Over-Delegation

| Principal | Right | GPO Target | GPO Scope | Why It's Wrong |
|---|---|---|---|---|
| `GRP-Dev-Users` | `WriteDacl` | `GPO-APP-SoftwareDeploy` | Dev + HQ Workstations (1,400 machines) | Devs controlling software deployment across all HQ workstations |
| `GRP-Finance-Admins` | `GenericWrite` | `GPO-APP-FinanceSoftware` | OU=Finance (400 machines) | Finance admins can inject startup scripts on all finance workstations |
| `ext_paloalto_mwilson` (vendor) | `GenericWrite` | `GPO-SEC-VPNConfig` | All workstations (2,600 machines) | External vendor can modify GPO affecting entire workforce |
| `GRP-Helpdesk-L2` | `WriteOwner` | `GPO-SEC-PasswordPolicy` | Domain Root (all objects) | Helpdesk can take ownership of domain-level password policy |
| `GRP-SCCM-Admins` | `GenericAll` | `GPO-SEC-WorkstationHardening` | All workstations + kiosks (2,800 machines) | SCCM team has full GPO control over entire Tier 2 |
| `m.petrov` (regular user!) | `GenericWrite` | `GPO-SEC-DCLogonBanner` | OU=Domain Controllers | Orphaned ACE: former DA has write to GPO linked to DCs |

---

### M16 - HR Over-Delegation to IT OU

| Principal | Right | Target | Why It's Wrong |
|---|---|---|---|
| `GRP-HR-Managers` | `GenericAll` | Users in `OU=IT Department` | HR managing IT user lifecycle has full control over IT staff accounts, including setting SPNs, modifying memberships |

---

### M17 - Object Ownership Never Transferred

| Owner | Owned Objects | Why It's Wrong |
|---|---|---|
| `j.morrison` (IT Director) | `ext_accenture_rsingh`, `ext_accenture_plee`, `ext_cognizant_agarwal`, `tmp_migration2024`, `svc_adconnect_old` | One user implicitly controls 5 sensitive accounts via creator ownership |
| `h.yamamoto` (Developer) | `DVLP-COREBANK-01`, `DVLP-COREBANK-02`, `APP-STAGING-01` | Developer owns servers that were promoted from staging to production |
| `GRP-IT-Operations` | `GRP-App-Support`, `GRP-Database-ReadAccess` | IT Ops controls other groups' ACLs via GenericWrite |

---

### M18 - Service Account Blast Radius

| Account | Control Scope | Why It's Wrong |
|---|---|---|
| `svc_sccm_push` | `GenericAll` over all workstations AND all servers | SCCM push account should only target workstations, not servers |
| `svc_monitoring_prod` | `ForceChangePassword` over all corporate users (via GRP-Helpdesk-L2) | Monitoring agent can reset business user passwords |
| `svc_backup_agent` | `GenericAll` over all file/backup servers + constrained deleg to DC | Backup account has control from file servers to domain controllers |

---

## Detection Guidance Notes

For each misconfiguration, the dataset should enable defenders to detect the issue through:

1. **Name-based heuristics**: "Does `GRP-Oracle-Admins` having `ForceChangePassword` over `OU=Finance` users make sense?"
2. **Stale account detection**: Last logon > 180 days + enabled + privileged rights
3. **Group nesting depth**: Any path > 3 levels of nesting should be flagged
4. **Tier crossing detection**: Any Tier 2 principal with rights on Tier 0/1 objects
5. **External account auditing**: Any `ext_*` account with access beyond its vendor group
6. **Service account hygiene**: Service accounts (`svc_*`) in human-role groups
7. **Ownership auditing**: Disabled accounts that own active groups/GPOs
8. **Delegation auditing**: Unconstrained delegation on non-DCs, constrained delegation to DCs
