"""Generate Group Policy Objects.

See generator-specs/02-module-object-generators.md § gpos.py.

Two populations are created:

1. Nine named attack-path-target GPOs. Their GUIDs are derived deterministically
   from the GPO name via uuid5, so other modules (attack_paths/gpo_abuse.py,
   relationships/gpo_links.py) can look them up cross-module without relying
   on allocation order.
2. Approximately sixteen baseline "noise" GPOs with random GUIDs.

After this module runs, consumers can use `store.gpo_by_name(display_name)` to
resolve any GPO back to its ADObject.
"""

from __future__ import annotations

import uuid

from faker import Faker

from generator import config
from generator.object_store import ADObject, ObjectStore
from generator.sid_manager import SIDManager

# Attack-path-target GPOs. Order matters only for readability.
NAMED_GPOS: list[str] = [
    "GPO-SEC-AuditPolicy",              # Linked: OU=Tier 0
    "GPO-Tier0-SoftwareDeployment",     # Linked: OU=Domain Controllers
    "GPO-APP-BranchKiosk",              # Linked: OU=Kiosk Terminals
    "GPO-APP-SoftwareDeploy",           # Linked: Dev + HQ Workstations
    "GPO-APP-FinanceSoftware",          # Linked: OU=Finance
    "GPO-SEC-VPNConfig",                # Linked: All Workstations
    "GPO-SEC-PasswordPolicy",           # Linked: Domain Root
    "GPO-SEC-WorkstationHardening",     # Linked: All Workstations + Kiosks
    "GPO-SEC-DCLogonBanner",            # Linked: OU=Domain Controllers
]

# Baseline "noise" GPOs. Sixteen entries reach the spec's ~25 GPO total.
BASELINE_GPOS: list[str] = [
    "GPO-Tier0-LogonRestrictions",
    "GPO-Tier1-LocalAdmin",
    "GPO-Tier1-Baseline",
    "GPO-Tier1-AuditPolicy",
    "GPO-Tier2-Baseline",
    "GPO-SEC-Firewall",
    "GPO-SEC-Antivirus",
    "GPO-SEC-DesktopLockScreen",
    "GPO-SEC-USBRestriction",
    "GPO-SEC-LogonHours",
    "GPO-APP-OfficeDeploy",
    "GPO-APP-BrowserConfig",
    "GPO-APP-PrintDeploy",
    "GPO-APP-MapDrives",
    "GPO-APP-JavaConfig",
    "GPO-APP-AdobeReader",
]

# Dedicated uuid5 namespace so named-GPO GUIDs are deterministic across runs
# and reproducible independently of the SIDManager's random allocator.
_GPO_NAMESPACE = uuid.UUID("6f3d9b2a-0e0f-4d6e-9a3e-7c6a3f1b2d4c")

_GPO_WHENCREATED_BASE = 1_600_000_000


def _deterministic_guid(display_name: str) -> str:
    return str(uuid.uuid5(_GPO_NAMESPACE, display_name)).upper()


def _gpo_dn(guid: str) -> str:
    return (
        f"CN={{{guid}}},CN=Policies,CN=System,"
        f"DC={config.NETBIOS_NAME},DC=LOCAL"
    )


def _gpcpath(guid: str) -> str:
    return (
        f"\\\\{config.DOMAIN_NAME}\\SYSVOL\\{config.DOMAIN_NAME}"
        f"\\POLICIES\\{{{guid}}}"
    )


def _build_gpo(display_name: str, guid: str, whencreated: int) -> ADObject:
    return ADObject(
        object_identifier=guid,
        object_type="GPO",
        properties={
            "domain": config.DOMAIN_NAME,
            "name": f"{display_name.upper()}@{config.DOMAIN_NAME}",
            "distinguishedname": _gpo_dn(guid),
            "domainsid": config.DOMAIN_SID,
            "isaclprotected": False,
            "whencreated": whencreated,
            "gpcpath": _gpcpath(guid),
        },
        aces=[],
        contained_by=None,   # per spec 02 § gpos.py
        extra={"display_name": display_name},
    )


def generate(store: ObjectStore, sid_mgr: SIDManager, faker: Faker) -> None:
    """Populate the store with the named + baseline GPOs."""
    idx = 0

    for display_name in NAMED_GPOS:
        idx += 1
        guid = _deterministic_guid(display_name)
        # Reserve the deterministic GUID so later random GUID allocations can't
        # collide with it (probabilistically impossible, but cheap to enforce).
        sid_mgr._issued_guids.add(guid)
        obj = _build_gpo(
            display_name=display_name,
            guid=guid,
            whencreated=_GPO_WHENCREATED_BASE + idx * 60,
        )
        store.add(obj)
        store.register_gpo(obj, display_name)

    for display_name in BASELINE_GPOS:
        idx += 1
        guid = sid_mgr.new_guid()
        obj = _build_gpo(
            display_name=display_name,
            guid=guid,
            whencreated=_GPO_WHENCREATED_BASE + idx * 60,
        )
        store.add(obj)
        store.register_gpo(obj, display_name)
