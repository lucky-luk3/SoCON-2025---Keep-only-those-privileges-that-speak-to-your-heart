"""Static configuration for the Meridian dataset generator.

All constants -- company profile, naming conventions, SID ranges, password
policies -- live here. Every other module imports from this file; no
hard-coded strings or magic numbers should appear elsewhere.

Source of truth: dataset-strategy/01-company-profile-and-structure.md
"""

from __future__ import annotations

# RID tables live in sid_manager to keep allocator logic and its data together;
# we re-export them here so other modules can do `from generator.config import
# RID_RANGES, WELL_KNOWN_RIDS, BUILTIN_LOCAL_SIDS`.
from generator.sid_manager import (
    BUILTIN_LOCAL_SIDS,
    RID_RANGES,
    WELL_KNOWN_RIDS,
)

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

SITES: dict[str, dict] = {
    "HQ":  {"city": "New York, NY",  "description": "Global headquarters / data center"},
    "BR1": {"city": "Chicago, IL",   "description": "Regional branch",   "employees": 300},
    "BR2": {"city": "Miami, FL",     "description": "Regional branch",   "employees": 200},
    "DR":  {"city": "Dallas, TX",    "description": "Disaster recovery site"},
}

# ---------- USER POPULATION ----------
DEPARTMENTS: dict[str, dict] = {
    "IT":          {"users": 250,  "ou": "IT Department"},
    "Finance":     {"users": 400,  "ou": "Finance"},
    "Operations":  {"users": 1200, "ou": "Operations"},
    "HR":          {"users": 100,  "ou": "Human Resources"},
    "Legal":       {"users": 80,   "ou": "Legal"},
    "Marketing":   {"users": 70,   "ou": "Marketing"},
    "Executives":  {"users": 20,   "ou": "Executives"},
}

EXTERNAL_VENDORS = ["accenture", "cognizant", "infosys", "splunk", "paloalto"]
CONTRACTOR_COUNT = 80
SERVICE_ACCOUNT_COUNT = 120
DISABLED_ACCOUNT_COUNT = 200
TEMP_ACCOUNT_COUNT = 10

# ---------- COMPUTER POPULATION ----------
WORKSTATION_COUNT = 2800    # split across sites
SERVER_COUNT = 400
DC_COUNT = 4                # DC-HQ-01, DC-HQ-02, DC-BR1-01, DC-DR-01

# ---------- GROUP POPULATION ----------
SECURITY_GROUP_COUNT = 200
DISTRIBUTION_GROUP_COUNT = 50
ROLE_GROUP_COUNT = 40
APPLICATION_GROUP_COUNT = 60

# ---------- NAMING CONVENTION TEMPLATES ----------
USER_PATTERNS: dict[str, str] = {
    "standard":  "{f}.{last}",               # j.morrison
    "tier2_adm": "{f}.{last}-adm",           # j.morrison-adm
    "tier1_adm": "{f}.{last}-t1adm",         # j.morrison-t1adm
    "tier0_adm": "{f}.{last}-t0adm",         # j.morrison-t0adm
    "service":   "svc_{app}_{role}",         # svc_oracle_backup
    "temp":      "tmp_{purpose}",            # tmp_migration2024
    "external":  "ext_{vendor}_{name}",      # ext_accenture_rsingh
}

COMPUTER_PATTERNS: dict[str, str] = {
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

GROUP_PATTERNS: dict[str, str] = {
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

GPO_PATTERNS: dict[str, str] = {
    "tier":     "GPO-{scope}-{function}",       # GPO-Tier0-LogonRestrictions
    "security": "GPO-SEC-{policy}",             # GPO-SEC-PasswordPolicy
    "app":      "GPO-APP-{name}",               # GPO-APP-OfficeDeploy
}

# ---------- PASSWORD POLICY / DOMAIN SETTINGS ----------
DOMAIN_SETTINGS: dict[str, object] = {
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

# LAPS coverage: workstations yes, servers NO (intentional misconfig).
LAPS_DEPLOYED_ON: dict[str, bool] = {"workstations": True, "servers": False}

# ---------- TIER MODEL ----------
TIER_0 = "Tier 0"   # DCs, Enterprise Admins, Domain Admins
TIER_1 = "Tier 1"   # Servers (DBs, apps, files, web, backup, SCCM, CA)
TIER_2 = "Tier 2"   # Workstations and workstation admins

TIER_OU_PATHS: dict[str, str] = {
    TIER_0: "OU=Tier 0,DC=MERIDIAN,DC=LOCAL",
    TIER_1: "OU=Tier 1,DC=MERIDIAN,DC=LOCAL",
    TIER_2: "OU=Tier 2,DC=MERIDIAN,DC=LOCAL",
}

# ---------- NOISE CONTROL ----------
NOISE_RATIO = 0.95                  # 95% of objects correctly configured
MISCONFIG_RATIO = 0.05              # 5% intentional needles in the haystack
STALE_ACCOUNT_LAST_LOGON_DAYS = 180  # > 180 days = stale

# ---------- REPRODUCIBILITY ----------
DEFAULT_SEED = 20250316  # matches SharpHound collection-date format


__all__ = [
    # Domain profile
    "DOMAIN_NAME",
    "DOMAIN_SID",
    "NETBIOS_NAME",
    "FOREST_FUNCTIONAL_LEVEL",
    "DOMAIN_FUNCTIONAL_LEVEL",
    # Company profile
    "COMPANY_NAME",
    "COMPANY_SHORT",
    "EMAIL_DOMAIN",
    "INDUSTRY",
    "SITES",
    # Population counts
    "DEPARTMENTS",
    "EXTERNAL_VENDORS",
    "CONTRACTOR_COUNT",
    "SERVICE_ACCOUNT_COUNT",
    "DISABLED_ACCOUNT_COUNT",
    "TEMP_ACCOUNT_COUNT",
    "WORKSTATION_COUNT",
    "SERVER_COUNT",
    "DC_COUNT",
    "SECURITY_GROUP_COUNT",
    "DISTRIBUTION_GROUP_COUNT",
    "ROLE_GROUP_COUNT",
    "APPLICATION_GROUP_COUNT",
    # Naming patterns
    "USER_PATTERNS",
    "COMPUTER_PATTERNS",
    "GROUP_PATTERNS",
    "GPO_PATTERNS",
    # Policy
    "DOMAIN_SETTINGS",
    "LAPS_DEPLOYED_ON",
    # Tier model
    "TIER_0",
    "TIER_1",
    "TIER_2",
    "TIER_OU_PATHS",
    # Noise control
    "NOISE_RATIO",
    "MISCONFIG_RATIO",
    "STALE_ACCOUNT_LAST_LOGON_DAYS",
    # Reproducibility
    "DEFAULT_SEED",
    # Re-exported from sid_manager
    "RID_RANGES",
    "WELL_KNOWN_RIDS",
    "BUILTIN_LOCAL_SIDS",
]
