# 03 - Module: `relationships/` (Baseline Wiring)

## Purpose

After `generators/` creates every object, the `relationships/` package wires the **baseline** connections that a healthy AD would have: group memberships, default ACLs, tier-appropriate sessions, local admin assignments, and GPO-to-OU links. This represents the ~95% "noise" in the dataset.

Misconfigurations and attack paths are injected later by `attack_paths/` on top of this baseline.

Source of truth: `dataset-strategy/03-misconfigurations-by-design.md` (what NOT to add here), `dataset-strategy/04-sharphound-output-mapping.md` (schema).

---

## Common Shape

Each sub-module exposes:

```python
def wire(store: ObjectStore, sid_mgr: SIDManager) -> None:
    """Add baseline relationships of this type to objects in `store`."""
```

Execution order is important; see § Module Order below.

---

## `relationships/memberships.py`

Adds entries to each group's `Members` array.

### Baseline Memberships

| Group | Members |
|---|---|
| `Domain Users` (513) | Every user in the domain (primary group, not stored in Members; SharpHound uses `PrimaryGroupSID`) |
| `Domain Computers` (515) | Every workstation (primary group) |
| `Domain Controllers` (516) | Every DC |
| `Domain Admins` (512) | Only Tier 0 admins (`*-t0adm`) -- **exactly one user** baseline: `j.morrison-t0adm`. The misconfig module later adds `m.chen-t1adm` and `svc_adconnect_old`. |
| `Enterprise Admins` (519) | `Administrator` only |
| `Schema Admins` (518) | empty baseline |
| `GRP-IT-Users` | All IT department employees (~250) |
| `GRP-Helpdesk-L1` | ~15 helpdesk L1 staff including `a.brooks` |
| `GRP-Helpdesk-L2` | ~10 L2 staff including `a.johnson` |
| `GRP-Server-SQL-Admins` | `m.chen-t1adm`, 2-3 other DBAs |
| `GRP-Oracle-Admins` | DBAs -- includes disabled `d.park` as baseline (stale membership) |
| `GRP-IT-Security` | ~10 security analysts including `l.fernandez` |
| `GRP-IT-Operations` | ~20 IT ops staff |
| `GRP-Marketing-Users` | All 70 Marketing users |
| `GRP-Dev-Users` | All 40 developers including `e.singh`, `k.tanaka`, `h.yamamoto` |
| `GRP-Finance-Admins` | 3 finance admins |
| `GRP-Executives` | All 20 C-suite |
| `GRP-Workstation-Admins-HQ` | ~15 helpdesk + ops staff including `a.brooks` |
| `GRP-Vendor-IT-Support` | External contractors: `ext_accenture_rsingh`, `ext_infosys_kumar`, `ext_cognizant_agarwal` (initially for M04 attack path) |
| `GRP-Vendor-Network` | `ext_paloalto_mwilson` |
| `GRP-Vendor-Monitoring` | `ext_splunk_jdoe` |
| Bulk app / distribution groups | 5-20 random users each for realism |

### Public API

```python
def add_member(group: ADObject, principal: ADObject) -> None:
    """Append {'ObjectIdentifier': <sid>, 'ObjectType': <type>} to group.Members."""

def nest_group(parent: ADObject, child: ADObject) -> None:
    """Nest child group inside parent group (adds child to parent.Members)."""
```

### Rules

1. Every regular user's `PrimaryGroupSID` = `<DOMAIN_SID>-513` (Domain Users) -- set by `users.py`
2. Every workstation's `PrimaryGroupSID` = `<DOMAIN_SID>-515`
3. Every DC's `PrimaryGroupSID` = `<DOMAIN_SID>-516`
4. Users appear in department groups, tier admin groups, and 1-3 role/app groups on average

---

## `relationships/acls.py`

Adds entries to every object's `Aces` array. ACE format (per SharpHound v2):

```python
{
    "PrincipalSID": "<sid or domain-prefixed builtin>",
    "PrincipalType": "Group" | "User" | "Computer",
    "RightName": "Owns" | "GenericAll" | "GenericWrite" | "WriteDacl"
               | "WriteOwner" | "AllExtendedRights" | "ForceChangePassword"
               | "AddMember" | "ReadLAPSPassword" | "AddKeyCredentialLink"
               | "WriteAccountRestrictions" | "GetChanges" | "GetChangesAll"
               | "GetChangesInFilteredSet" | "AddAllowedToAct"
               | "WriteSPN" | "ReadGMSAPassword",
    "IsInherited": True | False,
    "InheritanceHash": "",
}
```

### Baseline ACLs (Per-Type)

**Users** -- every user has:
```
Owns by Domain Admins
WriteDacl / WriteOwner / AllExtendedRights / GenericWrite by BUILTIN\Administrators
WriteDacl / WriteOwner by Domain Admins
ForceChangePassword by BUILTIN\Administrators
ForceChangePassword by Domain Admins
```

**Computers** -- every computer has:
```
Owns by Domain Admins
WriteDacl / WriteOwner / AllExtendedRights / GenericWrite by BUILTIN\Administrators
WriteDacl / WriteOwner by Domain Admins
```

**Groups** -- every group has:
```
Owns by Domain Admins
WriteDacl / WriteOwner / GenericWrite by BUILTIN\Administrators
WriteDacl / WriteOwner by Domain Admins
```

**GPOs** -- every GPO has:
```
Owns by Domain Admins
WriteDacl / WriteOwner / GenericWrite by Domain Admins
WriteDacl / WriteOwner / GenericWrite by Enterprise Admins
```

**OUs** -- every OU has:
```
Owns by Domain Admins
WriteDacl / WriteOwner / GenericWrite / AllExtendedRights by Domain Admins
```

### Tier-Appropriate Delegations (Baseline)

On top of the universal ACEs, the baseline adds:

| Principal | Right | Target | Purpose |
|---|---|---|---|
| `GRP-IT-Operations` | `GenericAll` | `OU=Tier 1` | IT Ops manages Tier 1 servers |
| `GRP-Workstation-Admins-HQ` | `GenericAll` | `OU=HQ Workstations` | Workstation admins manage HQ workstations |
| `GRP-Helpdesk-L1` | `ForceChangePassword` | Users in `OU=Corporate Users` (regular only) | Legitimate helpdesk password resets |
| `GRP-Helpdesk-L2` | `ForceChangePassword` | Users in `OU=Corporate Users` (regular only) | L2 password resets |
| `Tier 1 Admins` OU | Tier 1 admins own themselves | -- | Standard |

**Important**: The baseline helpdesk delegation covers `OU=Corporate Users` (regular users) but NOT `OU=Executives` or `OU=Tier 0/1 Admins`. The M03 misconfiguration will later add over-scoped ACEs that break this boundary.

### Public API

```python
def add_ace(target: ADObject, principal_sid: str, principal_type: str,
            right: str, inherited: bool = False) -> None:
    """Append an ACE to target.Aces."""

def apply_standard_object_aces(obj: ADObject, object_type: str) -> None:
    """Apply the universal baseline ACEs for that object type."""
```

---

## `relationships/sessions.py`

Wires `Sessions.Results` (and for DCs, `PrivilegedSessions.Results`) on computer objects.

### Baseline Session Rules

1. **Workstations**: Each workstation has 0-2 active sessions from users who legitimately use it (based on department + site).
2. **Servers**: Each server has 0-3 sessions from the admins who manage it (tier-matched).
3. **Domain Controllers**: Only Tier 0 admin sessions (`j.morrison-t0adm`).

### Attack-Path-Critical Sessions (placed in baseline so attack_paths/ can rely on them)

| Computer | Session(s) | Why |
|---|---|---|
| `SQL-COREBANK-01` | `m.chen-t1adm` | DBA logged into core banking DB |
| `APP-BRANCHCORE-01` | `m.chen-t1adm`, `d.kowalski-t1adm` | DBA and app admin manage branch system |
| `WEB-PORTAL-01` | `r.nakamura-t1adm` | Web admin logged in |
| `APP-SHAREPOINT-01` | `d.kowalski-t1adm`, `r.nakamura-t1adm` | App admins manage SharePoint |
| `APP-PAYMENT-01` | `svc_payment_proc` | Service account session |
| `WKS-HQ-00142` | `c.whitfield` (CFO), `j.morrison-t0adm` | Meeting room + Tier 0 violation |
| `WKS-HQ-00001` | `c.whitfield` (CFO) | CFO workstation |
| `WKS-BR1-00073` | `m.cohen-t1adm` | Branch admin session |
| `MGMT-SIEM-01` | `svc_monitoring_prod`, `ext_splunk_jdoe` | SIEM monitoring |
| `MGMT-SCCM-01` | `svc_sccm_push` | SCCM push |
| `FS-HQ-01` | (any admin authenticating) | Unconstrained delegation trap |
| `DC-HQ-01` | `j.morrison-t0adm` | Legit Tier 0 session |
| `DC-HQ-02` | `j.morrison-t0adm` | Legit Tier 0 session |

### Public API

```python
def add_session(computer: ADObject, user: ADObject,
                privileged: bool = False) -> None:
    """Append {'UserSID': ..., 'ComputerSID': ...} to Sessions.Results
       (or PrivilegedSessions.Results if privileged=True)."""
```

---

## `relationships/local_groups.py`

Populates `LocalGroups` on each computer: `Administrators`, `Remote Desktop Users`, `Distributed COM Users`, `Remote Management Users`.

### SharpHound `LocalGroups` Shape

```python
{
    "Results": [{"ObjectIdentifier": <sid>, "ObjectType": "Group" | "User"}],
    "Collected": True,
    "FailureReason": None,
    "Name": "Administrators",      # also "Remote Desktop Users", etc.
}
```

### Baseline Assignments

| Computer class | Administrators contains | RDP Users contains |
|---|---|---|
| Workstations | `GRP-Workstation-Admins-<SITE>`, `Domain Admins` | `GRP-Helpdesk-L1` |
| SQL Servers | `GRP-Server-SQL-Admins`, `Domain Admins` | -- |
| Web Servers | `GRP-Server-Web-Admins`, `Domain Admins` | -- |
| App Servers | `GRP-Server-App-Admins`, `Domain Admins` | -- |
| File Servers | `GRP-IT-Operations`, `Domain Admins` | -- |
| Backup Servers | `GRP-Backup-Operators`, `Domain Admins` | -- |
| SCCM / MGMT | `GRP-SCCM-Admins`, `Domain Admins` | -- |
| DCs | `Domain Admins` | -- |

### Public API

```python
def add_local_admin(computer: ADObject, principal: ADObject) -> None: ...
def add_rdp_user(computer: ADObject, principal: ADObject) -> None: ...
def add_dcom_user(computer: ADObject, principal: ADObject) -> None: ...
def add_psremote_user(computer: ADObject, principal: ADObject) -> None: ...
```

---

## `relationships/delegation.py`

Sets delegation flags on computers and service accounts.

### Baseline Flags

All computers default to:
- `unconstraineddelegation = False`
- `trustedtoauth = False`
- `AllowedToDelegate = []`
- `AllowedToAct = []`

### Delegation Attributes to Set Here (Baseline Legitimate Delegation)

| Computer / User | Flag | Target | Reason |
|---|---|---|---|
| DC-* | `unconstraineddelegation = True` | -- | DCs always have this |

Attack-path-relevant delegation (unconstrained on non-DCs, constrained to sensitive services, RBCD) is added by the corresponding attack path modules in `attack_paths/delegation_abuse.py`.

### Public API

```python
def set_unconstrained(obj: ADObject) -> None: ...
def set_constrained(obj: ADObject, spns: list[str]) -> None:
    """Sets trustedtoauth=True and AllowedToDelegate=spns."""
def set_rbcd(target_computer: ADObject, trusted_principal: ADObject) -> None:
    """Appends trusted_principal's SID to target_computer.AllowedToAct."""
```

---

## `relationships/gpo_links.py`

Populates `Links` on OUs and on the domain object. Each link entry:

```python
{"IsEnforced": False, "GUID": <gpo_guid>}
```

Also wires `ChildObjects` on OUs and containers (back-pointers from `ContainedBy`).

### Baseline GPO-to-OU Links

| GPO | Linked To |
|---|---|
| Default Domain Policy | Domain root |
| Default Domain Controllers Policy | `OU=Domain Controllers` |
| `GPO-Tier0-LogonRestrictions` | `OU=Tier 0` |
| `GPO-Tier0-SoftwareDeployment` | `OU=Domain Controllers` |
| `GPO-SEC-AuditPolicy` | `OU=Tier 0` |
| `GPO-Tier1-LocalAdmin` | `OU=Tier 1/Servers` |
| `GPO-Tier2-Baseline` | `OU=Tier 2` |
| `GPO-SEC-PasswordPolicy` | Domain root |
| `GPO-SEC-Firewall` | Domain root |
| `GPO-SEC-Antivirus` | Domain root |
| `GPO-SEC-WorkstationHardening` | `OU=HQ Workstations`, `OU=Branch Workstations`, `OU=Kiosk Terminals` |
| `GPO-SEC-VPNConfig` | All Workstations OUs |
| `GPO-SEC-DCLogonBanner` | `OU=Domain Controllers` |
| `GPO-APP-SoftwareDeploy` | `OU=HQ Workstations`, `OU=Developer Workstations` |
| `GPO-APP-FinanceSoftware` | `OU=Finance` |
| `GPO-APP-BranchKiosk` | `OU=Kiosk Terminals` |
| `GPO-APP-OfficeDeploy` | `OU=HQ Workstations`, `OU=Branch Workstations` |
| `GPO-APP-BrowserConfig` | `OU=HQ Workstations`, `OU=Branch Workstations` |

### Wiring ChildObjects

For each OU, populate `ChildObjects` from the `ContainedBy` backlinks set by the generators:

```python
for obj in store.all_objects():
    parent = obj.contained_by
    if parent:
        store.by_id(parent["ObjectIdentifier"]).child_objects.append({
            "ObjectIdentifier": obj.object_identifier,
            "ObjectType": obj.object_type,
        })
```

### Public API

```python
def link_gpo(gpo: ADObject, target_ou_or_domain: ADObject,
             enforced: bool = False) -> None: ...
def wire_child_objects(store: ObjectStore) -> None:
    """Walk all objects and populate ChildObjects from ContainedBy backlinks."""
```

---

## Module Order

`main.py` calls these in strict order (later modules depend on earlier state):

1. `memberships.wire(store, sid_mgr)`
2. `delegation.wire(store, sid_mgr)`            *(DCs get unconstrained set)*
3. `acls.wire(store, sid_mgr)`                  *(applies universal + delegated ACEs)*
4. `sessions.wire(store, sid_mgr)`
5. `local_groups.wire(store, sid_mgr)`
6. `gpo_links.wire(store, sid_mgr)`             *(GPO links and ChildObjects backlinks)*

After this, the store contains a fully-wired baseline. `attack_paths/` modules can now mutate objects in-place.

---

## Invariants to Preserve

When wiring the baseline, these invariants must hold (they will be intentionally broken later by attack path modules):

- No Tier 1 or Tier 2 admin is a member of `Domain Admins`
- No user has `unconstraineddelegation=True` set on their account
- No Tier 2 principal has ACEs on Tier 0 or Tier 1 objects
- No contractor (`ext_*`) is nested into an internal non-vendor group
- No service account is in a helpdesk group
- All disabled accounts have `enabled=False` and old `lastlogon`
- Every user has `admincount=False` unless they are a member of a protected group

The validator (`validator/path_checker.py`) checks these invariants before attack paths are injected and logs any pre-existing violations as bugs.

---

## Cross-References

- Baseline ACL templates: `dataset-strategy/04-sharphound-output-mapping.md` (example JSON)
- What NOT to do (misconfigs reserved for attack paths): `dataset-strategy/03-misconfigurations-by-design.md`
- Session placement: `dataset-strategy/02-attack-paths-catalog.md` (session-harvesting paths)
- Tier model: `dataset-strategy/01-company-profile-and-structure.md`
