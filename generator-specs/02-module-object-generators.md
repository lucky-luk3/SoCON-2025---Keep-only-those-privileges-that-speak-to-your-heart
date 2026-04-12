# 02 - Module: `generators/` (Object Creation)

## Purpose

The `generators/` package creates all AD object instances in the `ObjectStore` without wiring relationships between them. Each sub-module produces one object type, matching one SharpHound output file. Relationships (memberships, ACLs, sessions) are added later by the `relationships/` package.

Source of truth: `dataset-strategy/01-company-profile-and-structure.md` (structure), `dataset-strategy/04-sharphound-output-mapping.md` (schema).

---

## Common Shape of a Generator Module

Each file in `generators/` exposes a single top-level function:

```python
def generate(store: ObjectStore, sid_mgr: SIDManager, faker: Faker) -> None:
    """Populate store with all objects of this type."""
```

---

## `generators/domain.py`

Creates the single `MERIDIAN.LOCAL` domain object.

### Object Shape (from SharpHound v2 `domains.json`)

```python
{
  "GPOChanges": {
      "LocalAdmins": [], "RemoteDesktopUsers": [],
      "DcomUsers": [], "PSRemoteUsers": [],
      "AffectedComputers": []
  },
  "Properties": {
      "domain": "MERIDIAN.LOCAL",
      "name": "MERIDIAN.LOCAL",
      "distinguishedname": "DC=MERIDIAN,DC=LOCAL",
      "domainsid": DOMAIN_SID,
      "isaclprotected": False,
      "whencreated": <timestamp>,
      "machineaccountquota": 10,
      "minpwdlength": 8,
      "pwdhistorylength": 24,
      "lockoutthreshold": 5,
      "minpwdage": "1 day",
      "maxpwdage": "90 days",
      "lockoutduration": "30 minutes",
      "pwdproperties": 1,
      "functionallevel": "2016",
      "dsheuristics": None,
      "collected": True,
      "expirepasswordsonsmartcardonlyaccounts": True,
  },
  "ChildObjects": [],          # wired by ous.py / containers.py
  "Trusts": [],
  "Links": [],                 # wired by relationships/gpo_links.py
  "InheritanceHashes": [],
  "ForestRootIdentifier": DOMAIN_SID,
  "Aces": [],                  # wired by relationships/acls.py
  "ObjectIdentifier": DOMAIN_SID,
  "IsDeleted": False,
  "IsACLProtected": False,
  "ContainedBy": None
}
```

### Responsibilities

1. Build the domain object with settings from `config.DOMAIN_SETTINGS`
2. Register it in the store at `store.domain = ADObject(...)`
3. Leave `ChildObjects`, `Links`, `Aces`, `Trusts` empty for later wiring

---

## `generators/ous.py`

Creates the full OU tree from `dataset-strategy/01`. Every OU gets a GUID allocated via `SIDManager.new_guid()`.

### OU Tree to Create

```
OU=Tier 0
    OU=Domain Controllers
    OU=Tier0 Admins
    OU=Tier0 Servers
    OU=Tier0 Service Accounts
OU=Tier 1
    OU=Servers
        OU=Database Servers
        OU=Application Servers
        OU=File Servers
        OU=Mail Servers
        OU=Web Servers
        OU=Backup Servers
        OU=SCCM Servers
        OU=Certificate Servers
    OU=Tier1 Admins
    OU=Tier1 Service Accounts
OU=Tier 2
    OU=Workstations
        OU=HQ Workstations
        OU=Branch Workstations
        OU=Developer Workstations
        OU=Kiosk Terminals
    OU=Tier2 Admins
OU=Corporate Users
    OU=IT Department
    OU=Finance
    OU=Human Resources
    OU=Legal
    OU=Operations
    OU=Marketing
    OU=Executives
OU=Groups
    OU=Security Groups
    OU=Distribution Groups
    OU=Role Groups
    OU=Application Groups
OU=Service Accounts
    OU=SQL Service Accounts
    OU=Web Service Accounts
    OU=Backup Service Accounts
    OU=Monitoring Service Accounts
OU=Disabled Accounts
OU=Staging
```

### Object Shape

```python
{
  "GPOChanges": {"LocalAdmins": [], "RemoteDesktopUsers": [], ...},
  "Properties": {
      "domain": "MERIDIAN.LOCAL",
      "name": "DATABASE SERVERS@MERIDIAN.LOCAL",
      "distinguishedname": "OU=Database Servers,OU=Servers,OU=Tier 1,DC=MERIDIAN,DC=LOCAL",
      "domainsid": DOMAIN_SID,
      "description": "Production database servers",
      "whencreated": <timestamp>,
      "blocksinheritance": False,   # True for OU=Tier 0 to simulate tier isolation
  },
  "Links": [],
  "ChildObjects": [],
  "Aces": [],
  "ObjectIdentifier": <GUID>,
  "IsDeleted": False,
  "IsACLProtected": False,
  "ContainedBy": {"ObjectIdentifier": <parent_guid>, "ObjectType": "OU"} or domain
}
```

### Responsibilities

1. Recursively build the OU tree
2. Set `blocksinheritance = True` on `OU=Tier 0` (tier isolation)
3. Register each OU in `store.ous[guid]` and expose a helper `store.ou_by_dn(dn)`

---

## `generators/containers.py`

Creates the CN containers needed for BloodHound ingestion.

| Container | Distinguished Name | Purpose |
|---|---|---|
| `CN=Users` | `CN=Users,DC=MERIDIAN,DC=LOCAL` | Well-known users container |
| `CN=Computers` | `CN=Computers,DC=MERIDIAN,DC=LOCAL` | Well-known computers container |
| `CN=Builtin` | `CN=Builtin,DC=MERIDIAN,DC=LOCAL` | Built-in groups |
| `CN=System` | `CN=System,DC=MERIDIAN,DC=LOCAL` | AdminSDHolder, System |
| `CN=Policies` | `CN=Policies,CN=System,...` | GPO storage |
| `CN=NTDS Quotas` | `CN=NTDS Quotas,DC=MERIDIAN,DC=LOCAL` | Quota container |
| `CN=Program Data` | `CN=Program Data,DC=MERIDIAN,DC=LOCAL` | Program data |
| `CN=Managed Service Accounts` | `CN=Managed Service Accounts,DC=MERIDIAN,DC=LOCAL` | gMSA storage |

Object shape matches `containers.json` schema with `Properties`, `ChildObjects`, `Aces`, etc.

---

## `generators/gpos.py`

Creates the ~25 GPOs from `dataset-strategy/02` § GPO Abuse + `dataset-strategy/03` § M15.

### Required Named GPOs

```python
NAMED_GPOS = [
    # Attack path targets
    "GPO-SEC-AuditPolicy",               # Linked: OU=Tier 0
    "GPO-Tier0-SoftwareDeployment",      # Linked: OU=Domain Controllers
    "GPO-APP-BranchKiosk",               # Linked: OU=Kiosk Terminals
    "GPO-APP-SoftwareDeploy",            # Linked: Dev + HQ Workstations
    "GPO-APP-FinanceSoftware",           # Linked: OU=Finance
    "GPO-SEC-VPNConfig",                 # Linked: All Workstations
    "GPO-SEC-PasswordPolicy",            # Linked: Domain Root
    "GPO-SEC-WorkstationHardening",      # Linked: All Workstations + Kiosks
    "GPO-SEC-DCLogonBanner",             # Linked: OU=Domain Controllers

    # Baseline GPOs (noise)
    "GPO-Tier0-LogonRestrictions",
    "GPO-Tier1-LocalAdmin",
    "GPO-Tier2-Baseline",
    "GPO-SEC-Firewall",
    "GPO-SEC-Antivirus",
    "GPO-APP-OfficeDeploy",
    "GPO-APP-BrowserConfig",
    # ... up to ~25
]
```

### Object Shape

```python
{
  "Properties": {
      "domain": "MERIDIAN.LOCAL",
      "name": "GPO-SEC-AUDITPOLICY@MERIDIAN.LOCAL",
      "distinguishedname": "CN={<GUID>},CN=Policies,CN=System,DC=MERIDIAN,DC=LOCAL",
      "domainsid": DOMAIN_SID,
      "isaclprotected": False,
      "whencreated": <timestamp>,
      "gpcpath": "\\\\MERIDIAN.LOCAL\\SYSVOL\\MERIDIAN.LOCAL\\POLICIES\\{<GUID>}",
  },
  "Aces": [],
  "ObjectIdentifier": <GUID>,
  "IsDeleted": False,
  "IsACLProtected": False,
  "ContainedBy": None,
}
```

### Responsibilities

1. Create 9 named attack-path-target GPOs with deterministic GUIDs (for cross-module lookups)
2. Create ~16 baseline "noise" GPOs with random names
3. Expose `store.gpo_by_name(name)` helper

---

## `generators/users.py`

Generates ~2,700 user objects using `faker` for realistic names.

### Breakdown

| Category | Count | OU | RID range | Notes |
|---|---|---|---|---|
| Regular employees | 2,120 | `OU=Corporate Users/<dept>` | `user_regular` (2000-4999) | Distributed by dept |
| Tier 2 admins | 30 | `OU=Tier 2 Admins` | `tier2_admin` | `*-adm` suffix |
| Tier 1 admins | 20 | `OU=Tier 1 Admins` | `tier1_admin` | `*-t1adm` suffix |
| Tier 0 admins | 10 | `OU=Tier 0 Admins` | `tier0_admin` | `*-t0adm` suffix |
| Service accounts | 120 | `OU=Service Accounts/<type>` | `service` | `svc_*` |
| External contractors | 80 | `OU=Corporate Users/IT Department` | `external` | `ext_<vendor>_*` |
| Temporary accounts | 10 | `OU=Staging` (some `OU=Disabled`) | `temporary` | `tmp_*` |
| Disabled / stale | 200 | `OU=Disabled Accounts` | (reuses RIDs at creation) | `enabled=False`, old lastlogon |

**Named users** (from strategy docs 02 and 05) must be created with fixed samAccountNames so attack path modules can reference them by name.

### Required Named Users (List from Strategy)

```python
NAMED_USERS = {
    # IT (regular + admins)
    "j.morrison":      {"department": "IT", "title": "IT Director"},
    "j.morrison-t0adm":{"department": "IT", "title": "Tier 0 Admin", "tier": 0},
    "j.patel":         {"department": "IT", "title": "IT Helpdesk"},
    "a.johnson":       {"department": "IT", "title": "Helpdesk L2"},
    "a.brooks":        {"department": "IT", "title": "Helpdesk L1"},
    "l.fernandez":     {"department": "IT", "title": "IT Security Analyst"},
    "m.chen-t1adm":    {"department": "IT", "title": "Tier 1 DBA Admin", "tier": 1},
    "r.nakamura-t1adm":{"department": "IT", "title": "Tier 1 Web Admin",  "tier": 1},
    "d.kowalski-t1adm":{"department": "IT", "title": "Tier 1 App Admin",  "tier": 1},
    "m.cohen-t1adm":   {"department": "IT", "title": "Branch IT Admin",   "tier": 1},
    "p.nguyen":        {"department": "IT", "title": "IT Support"},

    # Business users (in attack paths)
    "s.okafor":        {"department": "Marketing",  "title": "Marketing Analyst"},
    "c.whitfield":     {"department": "Executives", "title": "CFO"},
    "t.blackwell":     {"department": "Executives", "title": "CEO"},
    "r.martinez":      {"department": "Operations", "title": "Operations Manager"},
    "e.singh":         {"department": "IT",         "title": "Developer"},
    "k.tanaka":        {"department": "IT",         "title": "Developer"},
    "n.williams":      {"department": "HR",         "title": "HR Manager"},
    "v.hernandez":     {"department": "Finance",    "title": "Finance Analyst"},
    "h.yamamoto":      {"department": "IT",         "title": "Senior Developer"},
    "g.thompson":      {"department": "Operations", "title": "Branch Manager BR1"},
    "t.garcia":        {"department": "IT",         "title": "Application Manager"},
    "m.petrov":        {"department": "Operations", "title": "Regular user"},

    # Stale/disabled
    "b.rossi":         {"department": "IT", "title": "Former contractor", "enabled": False},
    "d.park":          {"department": "IT", "title": "Former DBA",        "enabled": False},
    "tmp_migration2024":{"department": "IT","title": "Temporary migration acct",
                         "enabled": False, "passwordnotreqd": True},

    # External contractors
    "ext_accenture_rsingh":   {"vendor": "accenture"},
    "ext_accenture_plee":     {"vendor": "accenture"},
    "ext_cognizant_agarwal":  {"vendor": "cognizant"},
    "ext_infosys_kumar":      {"vendor": "infosys", "enabled": True},  # should be disabled
    "ext_splunk_jdoe":        {"vendor": "splunk"},
    "ext_paloalto_mwilson":   {"vendor": "paloalto"},
}
```

### Required Named Service Accounts

```python
NAMED_SERVICE_ACCOUNTS = {
    "svc_sqlserver_reporting": {
        "spn": ["MSSQLSvc/SQL-COREBANK-01.MERIDIAN.LOCAL:1433"],
        "pwdneverexpires": True,
        "supportedencryptiontypes": 0x4,  # DES only
    },
    "svc_iis_portal": {
        "spn": ["HTTP/WEB-PORTAL-01.MERIDIAN.LOCAL"],
        "pwdneverexpires": True,
    },
    "svc_backup_agent": {
        "trustedtoauth": True,
        "allowedtodelegate": ["CIFS/DC-HQ-01.MERIDIAN.LOCAL"],
    },
    "svc_adconnect_old": {
        "enabled": True,
        "pwdneverexpires": True,
        "lastlogon_days_ago": 400,
    },
    "svc_corebank_prod":     {},
    "svc_sccm_push":         {},
    "svc_monitoring_prod":   {},
    "svc_oracle_backup":     {"pwdneverexpires": True},
    "svc_oracle_finance":    {},
    "svc_branch_atm":        {},
    "svc_exchange_old":      {"admincount": True, "enabled": False},  # admincount orphan
    "svc_payment_proc":      {},
}
```

### User Object Shape

See `dataset-strategy/04-sharphound-output-mapping.md` § users.json. Key generator responsibilities:

- `samaccountname` lowercase, `name` uppercase
- `distinguishedname` reflects OU placement
- `whencreated` realistic (spread 1-10 years ago)
- `lastlogon` / `lastlogontimestamp` for active users: within last 30 days
- Disabled users: last logon 180-500 days ago
- `useraccountcontrol`: 512 (normal) / 514 (disabled) / 66048 (PwdNeverExpires) combined with bit flags
- `displayname` = `First Last`, `email` = `first.last@meridianbank.com`, `UPN` = `samaccountname@MERIDIAN.LOCAL`
- `title` from `data/department_titles.json` keyed by department
- `description` short, realistic (e.g., "IT Director - Infrastructure")

### Responsibilities

1. Create named users first (with fixed SIDs for reference)
2. Create bulk regular users, distributed by department per `DEPARTMENTS` config
3. Create admin accounts in tier-appropriate OUs
4. Create service accounts in `OU=Service Accounts/<type>`
5. Create external contractors and temporary accounts
6. Create 200 disabled/stale accounts in `OU=Disabled Accounts`
7. Apply password / encryption / admincount flags per `NAMED_SERVICE_ACCOUNTS` table

---

## `generators/computers.py`

Generates ~3,200 computers.

### Breakdown

| Category | Count | OU | Name pattern |
|---|---|---|---|
| Domain Controllers | 4 | `OU=Domain Controllers` | `DC-HQ-01`, `DC-HQ-02`, `DC-BR1-01`, `DC-DR-01` |
| Certificate Authorities | 1 | `OU=Certificate Servers` | `MIB-CA-01` |
| SQL Servers | ~10 | `OU=Database Servers` | `SQL-COREBANK-01`, `SQL-TRADING-01`, `SQL-REPORTING-01`, `SQL-RISK-01`, ... |
| Oracle Servers | ~5 | `OU=Database Servers` | `ORA-TRADING-01`, ... |
| Application Servers | ~60 | `OU=Application Servers` | `APP-PAYMENT-01`, `APP-PAYROLL-01`, `APP-SHAREPOINT-01`, `APP-BRANCHCORE-01`, `APP-LEGACY-01`, ... |
| Web Servers | ~20 | `OU=Web Servers` | `WEB-PORTAL-01`, `WEB-MARKETING-01`, ... |
| File Servers | ~15 | `OU=File Servers` | `FS-HQ-01`, ... |
| Backup Servers | ~5 | `OU=Backup Servers` | `BKP-HQ-01`, ... |
| Exchange / Mail | ~3 | `OU=Mail Servers` | `EXC-HQ-01` |
| SCCM / Mgmt | ~5 | `OU=SCCM Servers` | `SCCM-01`, `MGMT-SIEM-01`, `MGMT-SCCM-01`, `MGMT-SYSLOG-01` |
| Developer servers | ~5 | `OU=Application Servers` | `DVLP-COREBANK-01`, `DVLP-COREBANK-02`, `APP-STAGING-01` |
| HQ workstations | ~1,400 | `OU=HQ Workstations` | `WKS-HQ-00001` -- `WKS-HQ-01400` |
| Branch workstations | ~800 | `OU=Branch Workstations` | `WKS-BR1-*`, `WKS-BR2-*` |
| Developer workstations | ~100 | `OU=Developer Workstations` | `DEV-HQ-00001`-- |
| Kiosks | ~50 | `OU=Kiosk Terminals` | `KIOSK-BR1-*`, `KIOSK-BR2-*` |

**Named computers** that attack paths reference (must be created with fixed SIDs):
`DC-HQ-01`, `DC-HQ-02`, `DC-BR1-01`, `DC-DR-01`, `MIB-CA-01`, `SQL-COREBANK-01`, `SQL-TRADING-01`, `ORA-TRADING-01`, `WEB-PORTAL-01`, `WEB-MARKETING-01`, `APP-PAYMENT-01`, `APP-PAYROLL-01`, `APP-SHAREPOINT-01`, `APP-BRANCHCORE-01`, `APP-LEGACY-01`, `FS-HQ-01`, `BKP-HQ-01`, `MGMT-SIEM-01`, `MGMT-SCCM-01`, `MGMT-SYSLOG-01`, `WKS-HQ-00001` (CFO), `WKS-HQ-00142` (meeting room), `WKS-BR1-00073`.

### Computer Object Shape

Standard SharpHound `computers.json` schema (see `dataset-strategy/04-sharphound-output-mapping.md`). Generator sets:

- `samaccountname` = `<NAME>$`
- `name` = `<NAME>.MERIDIAN.LOCAL`
- `operatingsystem` by role (servers: Win Server 2016/2019/2022; workstations: Win 10/11; `APP-LEGACY-01`: Win Server 2008 R2)
- `haslaps` = True on workstations and kiosks, False on servers (misconfig)
- `isdc` = True on DCs
- Empty `Sessions`, `LocalGroups`, `AllowedToDelegate`, `AllowedToAct` (wired later)
- `unconstraineddelegation` default False

### Responsibilities

1. Create named computers with fixed SIDs
2. Generate bulk workstations / servers in numerical sequence
3. Assign `operatingsystem` from a realistic distribution
4. Set `haslaps` per `LAPS_DEPLOYED_ON`
5. Pre-populate empty container arrays -- relationships module fills them

---

## `generators/groups.py`

Generates ~350 groups. Must create:

1. **Well-known groups** with fixed RIDs: Domain Admins (512), Domain Users (513), Domain Computers (515), Domain Controllers (516), Schema Admins (518), Enterprise Admins (519), etc.
2. **Named security groups** referenced by attack paths (see below).
3. **Bulk baseline groups** (distribution lists, app groups, etc.) for noise.

### Required Named Groups (from strategy docs 02 and 05)

```python
NAMED_GROUPS = [
    # Helpdesk tiers
    "GRP-Helpdesk-L1", "GRP-Helpdesk-L2",

    # Server admins
    "GRP-Server-SQL-Admins", "GRP-Server-Web-Admins", "GRP-Server-App-Admins",

    # Database admins
    "GRP-Oracle-Admins",

    # IT departments
    "GRP-IT-Users", "GRP-IT-Security", "GRP-IT-Operations",

    # Business users
    "GRP-Marketing-Users", "GRP-Dev-Users", "GRP-Finance-Admins",
    "GRP-HR-Managers", "GRP-HR-IT-Liaison",

    # Branch
    "GRP-Branch-Admins", "GRP-Branch-Managers-BR1", "GRP-ATM-Management",

    # App support
    "GRP-App-Owners", "GRP-App-Support", "GRP-Database-ReadAccess",

    # Workstations
    "GRP-Workstation-Admins-HQ",

    # SCCM/PKI
    "GRP-SCCM-Admins", "GRP-PKI-Operators",

    # Vendors
    "GRP-Vendor-IT-Support", "GRP-Vendor-Dev", "GRP-Vendor-Network",
    "GRP-Vendor-Monitoring", "GRP-AD-Monitoring",

    # Privileged
    "GRP-Tier0-Admins", "GRP-Directory-Replication",
    "GRP-Backup-Operators", "GRP-SharePoint-Admins", "GRP-SharePoint-Contributors",

    # VPN
    "GRP-VPN-FullAccess", "GRP-VPN-Restricted",

    # Executives / Finance
    "GRP-Executives",
]
```

### Group Object Shape

Standard SharpHound `groups.json` schema. Generator sets:

- `samaccountname` = group name (keeps original casing)
- `name` = `<NAME>@MERIDIAN.LOCAL` (uppercase)
- `distinguishedname` under `OU=Security Groups` (or role/distribution/application OU)
- Empty `Members` and `Aces` -- wired by relationships module
- `admincount` = False by default; True for protected groups (Domain Admins, etc.)

### Responsibilities

1. Create well-known groups with fixed RIDs and `admincount=True` where protected
2. Create named groups with fixed SIDs
3. Create bulk groups to reach the target count
4. Expose `store.group_by_name(name)` helper

---

## Cross-References

- Company / population sizes: `config.py` (see `01-module-config.md`)
- JSON schema per file: `dataset-strategy/04-sharphound-output-mapping.md`
- Named objects to preserve: `dataset-strategy/00-overview.md` § Named Objects Quick Reference
- Tier OU paths: `dataset-strategy/01-company-profile-and-structure.md` § Active Directory OU Structure
