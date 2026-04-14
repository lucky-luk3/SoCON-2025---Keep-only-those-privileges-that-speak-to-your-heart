"""Generate the single MERIDIAN.LOCAL domain object.

See generator-specs/02-module-object-generators.md § domain.py.

Only the Properties dict is populated in this phase. `ChildObjects`, `Aces`,
`Links`, and `Trusts` are wired later by the relationships phase.
"""

from __future__ import annotations

from faker import Faker

from generator import config
from generator.object_store import ADObject, ObjectStore
from generator.sid_manager import SIDManager

# Fixed "domain created" timestamp. Reproducibility matters more than realism:
# every run must yield byte-identical output for a given seed.
_DOMAIN_WHENCREATED = 1_600_000_000  # 2020-09-13 UTC


def _build_properties() -> dict:
    settings = config.DOMAIN_SETTINGS
    return {
        "domain": config.DOMAIN_NAME,
        "name": config.DOMAIN_NAME,
        "distinguishedname": f"DC={config.NETBIOS_NAME},DC=LOCAL",
        "domainsid": config.DOMAIN_SID,
        "isaclprotected": False,
        "whencreated": _DOMAIN_WHENCREATED,
        "machineaccountquota": settings["machineaccountquota"],
        "minpwdlength": settings["minpwdlength"],
        "pwdhistorylength": settings["pwdhistorylength"],
        "lockoutthreshold": settings["lockoutthreshold"],
        "minpwdage": settings["minpwdage"],
        "maxpwdage": settings["maxpwdage"],
        "lockoutduration": settings["lockoutduration"],
        "pwdproperties": settings["pwdproperties"],
        "functionallevel": settings["functionallevel"],
        "dsheuristics": None,
        "collected": True,
        "expirepasswordsonsmartcardonlyaccounts": True,
    }


def generate(store: ObjectStore, sid_mgr: SIDManager, faker: Faker) -> None:
    """Populate the store with the MERIDIAN.LOCAL domain object."""
    domain_obj = ADObject(
        object_identifier=config.DOMAIN_SID,
        object_type="Domain",
        properties=_build_properties(),
        aces=[],
        contained_by=None,
        child_objects=[],   # wired by ous.py / containers.py in a later phase
        links=[],           # wired by relationships/gpo_links.py
        extra={
            "GPOChanges": {
                "LocalAdmins": [],
                "RemoteDesktopUsers": [],
                "DcomUsers": [],
                "PSRemoteUsers": [],
                "AffectedComputers": [],
            },
            "Trusts": [],
            "InheritanceHashes": [],
            "ForestRootIdentifier": config.DOMAIN_SID,
        },
    )
    store.add(domain_obj)
    store.domain = domain_obj
