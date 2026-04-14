"""Generate the CN=... containers needed for BloodHound ingestion.

See generator-specs/02-module-object-generators.md § containers.py.
"""

from __future__ import annotations

from faker import Faker

from generator import config
from generator.object_store import ADObject, ObjectStore
from generator.sid_manager import SIDManager

# (CN name, parent distinguished-name relative to domain root). If parent_rel
# is None the container sits directly under the domain.
CONTAINER_SPECS: list[tuple[str, str | None]] = [
    ("Users",                    None),
    ("Computers",                None),
    ("Builtin",                  None),
    ("System",                   None),
    ("Policies",                 "CN=System"),
    ("NTDS Quotas",              None),
    ("Program Data",             None),
    ("Managed Service Accounts", None),
]

_CONTAINER_WHENCREATED_BASE = 1_600_000_000


def _domain_dn() -> str:
    return f"DC={config.NETBIOS_NAME},DC=LOCAL"


def _dn_for(name: str, parent_rel: str | None) -> str:
    domain_dn = _domain_dn()
    if parent_rel is None:
        return f"CN={name},{domain_dn}"
    return f"CN={name},{parent_rel},{domain_dn}"


def _build_properties(name: str, dn: str, whencreated: int) -> dict:
    return {
        "domain": config.DOMAIN_NAME,
        "name": f"{name.upper()}@{config.DOMAIN_NAME}",
        "distinguishedname": dn,
        "domainsid": config.DOMAIN_SID,
        "isaclprotected": False,
        "whencreated": whencreated,
    }


def generate(store: ObjectStore, sid_mgr: SIDManager, faker: Faker) -> None:
    """Populate the store with the well-known CN containers."""
    for idx, (name, parent_rel) in enumerate(CONTAINER_SPECS, start=1):
        dn = _dn_for(name, parent_rel)
        guid = sid_mgr.new_guid()
        obj = ADObject(
            object_identifier=guid,
            object_type="Container",
            properties=_build_properties(
                name=name,
                dn=dn,
                whencreated=_CONTAINER_WHENCREATED_BASE + idx * 60,
            ),
            aces=[],
            # Every container is logically inside the domain. Nested containers
            # (CN=Policies under CN=System) keep their SharpHound ContainedBy
            # pointing at the domain -- parentage is expressed via DN only.
            contained_by={
                "ObjectIdentifier": config.DOMAIN_SID,
                "ObjectType": "Domain",
            },
            child_objects=[],   # wired later
        )
        store.add(obj)
        store.register_container(obj)
