# 01 - Module: `config.py` and `sid_manager.py`

## Purpose

These two modules hold all static configuration: company profile, naming conventions, SID ranges, password policies, and the SID allocator that guarantees cross-file consistency. Every other module imports from here -- no hard-coded strings or magic numbers outside this module.

Source of truth: `dataset-strategy/01-company-profile-and-structure.md`.

---

## `config.py`

### Responsibilities

1. Define the domain profile (name, SID prefix, functional level)
2. Define the fictional company profile (departments, headcount, sites)
3. Define naming convention patterns (users, computers, groups, GPOs)
4. Define SID allocation ranges
5. Define default password policy and domain settings
6. Expose constants that other modules import

### Constants

```python
# ---------- DOMAIN PROFILE ----------
DOMAIN_NAME = "MERIDIAN.LOCAL"
DOMAIN_SID = "S-1-5-21-3218743100-2847519641-1740010845"
NETBIOS_NAME = "MERIDIAN"
FOREST_FUNCTIONAL_LEVEL = "2016"
DOMAIN_FUNCTIONAL_LEVEL = "2016"

# ---------- COMPANY PROFILE ----------
COMPANY_NAME = "Meridian International Bank"
COMPANY_SHORT = "MIB"
EMAIL_DOMAIN = "meridianbank.com"
INDUSTRY = "Financial services"

SITES = {
    "HQ":  {"city": "New York, NY",  "description": "Global headquarters / data center"},
    "BR1": {"city": "Chicago, IL",   "description": "Regional branch",   "employees": 300},
    "BR2": {"city": "Miami, FL",     "description": "Regional branch",   "employees": 200},
    "DR":  {"city": "Dallas, TX",    "description": "Disaster recovery site"},
}

# ---------- USER POPULATION ----------
DEPARTMENTS = {
    "IT":          {"users": 250,  "ou": "IT Department"},
    "Finance":     {"users": 400,  "ou": "Finance"},
    "Operations":  {"users": 1200, "ou": "Operations"},
    "HR":          {"users": 100,  "ou": "Human Resources"},
    "Legal":       {"users": 80,   "ou": "Legal"},
    "Marketing":   {"users": 70,   "ou": "Marketing"},
    "Executives":  {"users": 20,   "ou": "Executives"},
}

EXTERNAL_VENDORS = ["accenture", "cognizant", "infosys", "splunk", "paloalto"]
CONTRACTOR_COUNT     = 80
SERVICE_ACCOUNT_COUNT = 120
DISABLED_ACCOUNT_COUNT = 200
TEMP_ACCOUNT_COUNT   = 10

# ---------- COMPUTER POPULATION ----------
WORKSTATION_COUNT = 2800    # split across sites
SERVER_COUNT      = 400
DC_COUNT          = 4       # DC-HQ-01, DC-HQ-02, DC-BR1-01, DC-DR-01

# ---------- GROUP POPULATION ----------
SECURITY_GROUP_COUNT      = 200
DISTRIBUTION_GROUP_COUNT  = 50
ROLE_GROUP_COUNT          = 40
APPLICATION_GROUP_COUNT   = 60
```

### Naming Convention Templates

```python
USER_PATTERNS = {
    "standard":  "{f}.{last}",               # j.morrison
    "tier2_adm": "{f}.{last}-adm",           # j.morrison-adm
    "tier1_adm": "{f}.{last}-t1adm",         # j.morrison-t1adm
    "tier0_adm": "{f}.{last}-t0adm",         # j.morrison-t0adm
    "service":   "svc_{app}_{role}",         # svc_oracle_backup
    "temp":      "tmp_{purpose}",            # tmp_migration2024
    "external":  "ext_{vendor}_{name}",      # ext_accenture_rsingh
}

COMPUTER_PATTERNS = {
    "dc":          "DC-{site}-{nn:02d}",              # DC-HQ-01
    "ca":          "MIB-CA-{nn:02d}",                 # MIB-CA-01
    "sql":         "SQL-{app}-{nn:02d}",              # SQL-COREBANK-01
    "oracle":      "ORA-{app}-{nn:02d}",              # ORA-TRADING-01
    "app":         "APP-{name}-{nn:02d}",             # APP-PAYMENT-01
    "web":         "WEB-{name}-{nn:02d}",             # WEB-PORTAL-01
    "fileserver":  "FS-{site}-{nn:02d}",              # FS-HQ-01
    "backup":      "BKP-{site}-{nn:02d}",             # BKP-HQ-01
    "exchange":    "EXC-{site}-{nn:02d}",             # EXC-HQ-01
    "sccm":        "SCCM-{nn:02d}",                   # SCCM-01
    "workstation": "WKS-{site}-{nn:05d}",             # WKS-HQ-00142
    "developer":   "DEV-{site}-{nn:05d}",             # DEV-HQ-00023
    "kiosk":       "KIOSK-{site}-{nn:03d}",           # KIOSK-BR1-005
    "dvlp":        "DVLP-{app}-{nn:02d}",             # DVLP-COREBANK-01
    "mgmt":        "MGMT-{func}-{nn:02d}",            # MGMT-SIEM-01
}

GROUP_PATTERNS = {
    "dept_users":    "GRP-{dept}-Users",
    "app_admins":    "GRP-{app}-Admins",
    "app_users":     "GRP-{app}-Users",
    "server_admins": "GRP-Server-{role}-Admins",
    "ws_admins":     "GRP-Workstation-Admins-{site}",
    "helpdesk":      "GRP-Helpdesk-{tier}",
    "vpn":           "GRP-VPN-{level}",
    "distribution":  "DL-{name}",
    "role":          "ROL-{function}",
    "privileged":    "PAG-{app}-{perm}",
}

GPO_PATTERNS = {
    "tier":     "GPO-{scope}-{function}",       # GPO-Tier0-LogonRestrictions
    "security": "GPO-SEC-{policy}",             # GPO-SEC-PasswordPolicy
    "app":      "GPO-APP-{name}",               # GPO-APP-OfficeDeploy
}
```

### Password Policy / Domain Settings

```python
DOMAIN_SETTINGS = {
    "machineaccountquota":  10,       # Misconfiguration (default)
    "minpwdlength":         8,        # Weak
    "pwdhistorylength":     24,
    "lockoutthreshold":     5,
    "minpwdage":            "1 day",
    "maxpwdage":            "90 days",
    "lockoutduration":      "30 minutes",
    "pwdproperties":        1,
    "functionallevel":      "2016",
    "krbtgt_last_rotated":  "2+ years ago",   # Misconfiguration
}

# LAPS coverage: workstations yes, servers NO (intentional misconfig)
LAPS_DEPLOYED_ON = {"workstations": True, "servers": False}
```

### Tier Model Constants

```python
TIER_0 = "Tier 0"   # DCs, Enterprise Admins, Domain Admins
TIER_1 = "Tier 1"   # Servers (DBs, apps, files, web, backup, SCCM, CA)
TIER_2 = "Tier 2"   # Workstations and workstation admins

TIER_OU_PATHS = {
    TIER_0: "OU=Tier 0,DC=MERIDIAN,DC=LOCAL",
    TIER_1: "OU=Tier 1,DC=MERIDIAN,DC=LOCAL",
    TIER_2: "OU=Tier 2,DC=MERIDIAN,DC=LOCAL",
}
```

### Misconfiguration Ratios (Noise Control)

```python
NOISE_RATIO = 0.95                  # 95% of objects correctly configured
MISCONFIG_RATIO = 0.05              # 5% are the intentional needles in the haystack
STALE_ACCOUNT_LAST_LOGON_DAYS = 180 # > 180 days = stale
```

---

## `sid_manager.py`

### Responsibilities

1. Allocate unique RIDs from the custom ranges defined in `dataset-strategy/04-sharphound-output-mapping.md`
2. Produce full SIDs (`DOMAIN_SID + "-" + RID`) for users, computers, groups, service accounts
3. Generate GUIDs for OUs, GPOs, and containers
4. Reserve well-known RIDs (500, 512, 513, etc.)
5. Prevent collisions across all generator modules

### RID Allocation Ranges (per strategy doc 04)

```python
RID_RANGES = {
    "tier0_admin":   (1000, 1099),   # j.morrison-t0adm, etc.
    "tier1_admin":   (1100, 1199),   # m.chen-t1adm, r.nakamura-t1adm, etc.
    "tier2_admin":   (1200, 1299),   # workstation admins
    "service":       (1300, 1499),   # svc_*
    "external":      (1500, 1599),   # ext_*
    "temporary":     (1600, 1699),   # tmp_*
    "reserved":      (1700, 1999),   # growth
    "user_regular":  (2000, 4999),   # ~2,200 regular users
    "group_sec":     (5000, 5499),   # GRP-*
    "group_dist":    (5500, 5699),   # DL-*
    "group_role":    (5700, 5899),   # ROL-*
    "group_app":     (5900, 5999),   # PAG-*
    "computer_srv":  (6000, 8999),   # Servers
    "computer_wks":  (9000, 19999),  # Workstations
}

WELL_KNOWN_RIDS = {
    500: "Administrator",
    501: "Guest",
    502: "KRBTGT",
    512: "Domain Admins",
    513: "Domain Users",
    514: "Domain Guests",
    515: "Domain Computers",
    516: "Domain Controllers",
    518: "Schema Admins",
    519: "Enterprise Admins",
    521: "Read-only Domain Controllers",
    525: "Protected Users",
    526: "Key Admins",
    527: "Enterprise Key Admins",
}

# SharpHound represents built-in local groups with a domain-prefixed SID
# e.g. MYLAB.LOCAL-S-1-5-32-544 (Administrators)
BUILTIN_LOCAL_SIDS = {
    544: "Administrators",
    545: "Users",
    546: "Guests",
    551: "Backup Operators",
    555: "Remote Desktop Users",
    562: "Distributed COM Users",
    580: "Remote Management Users",
}
```

### Public API

```python
class SIDManager:
    def __init__(self, domain_sid: str = DOMAIN_SID):
        self.domain_sid = domain_sid
        self._next_rid: dict[str, int] = {k: rng[0] for k, rng in RID_RANGES.items()}
        self._used_rids: set[int] = set(WELL_KNOWN_RIDS.keys())

    def allocate_rid(self, category: str) -> int:
        """Return a fresh RID from the given category range."""

    def build_sid(self, rid: int) -> str:
        """Return f"{self.domain_sid}-{rid}"."""

    def allocate_sid(self, category: str) -> str:
        """Allocate RID in `category` and return the full SID."""

    def builtin_local_sid(self, rid: int) -> str:
        """Return domain-prefixed local SID, e.g. 'MERIDIAN.LOCAL-S-1-5-32-544'."""

    def new_guid(self) -> str:
        """Return an uppercase RFC 4122 GUID for OUs / GPOs / containers."""

    def stats(self) -> dict[str, int]:
        """Return per-category RID usage for the stats report."""
```

### Error Handling

- Raise `RIDExhaustedError(category)` if a category range is full -- signals that population counts in `config.py` exceed the reserved range.
- Raise `SIDCollisionError(sid)` if the same SID is requested twice -- signals a logic bug in an upstream module.

---

## Testing

Unit tests for `config.py` / `sid_manager.py` should verify:

1. Every `RID_RANGES` category starts above 1000 (no collision with well-known RIDs)
2. `allocate_rid("user_regular")` called 3000 times raises `RIDExhaustedError`
3. `build_sid(512)` returns the Domain Admins SID
4. `new_guid()` returns RFC 4122 format, is unique across 100,000 calls
5. `builtin_local_sid(544)` returns `"MERIDIAN.LOCAL-S-1-5-32-544"`

---

## Cross-References

- Company profile values: `dataset-strategy/01-company-profile-and-structure.md`
- RID range definitions: `dataset-strategy/04-sharphound-output-mapping.md` § SID Assignment Plan
- Tier model: `dataset-strategy/01` § Active Directory OU Structure
