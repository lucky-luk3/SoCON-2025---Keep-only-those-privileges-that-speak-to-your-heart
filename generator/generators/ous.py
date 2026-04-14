"""Generate the MERIDIAN.LOCAL OU tree.

See generator-specs/02-module-object-generators.md § ous.py.

The tree mirrors dataset-strategy/01 § Active Directory OU Structure. Every
OU gets a GUID from the SIDManager. `OU=Tier 0` has blocksinheritance=True to
simulate tier isolation; all other OUs default to False.

Relationships (ACEs, GPO links, ChildObjects) are left empty for later
prompts; this module is purely structural.
"""

from __future__ import annotations

from faker import Faker

from generator import config
from generator.object_store import ADObject, ObjectStore
from generator.sid_manager import SIDManager

# Nested list-of-tuples so the declaration order matches the spec. Each entry
# is (ou_name, children). Leaf OUs get an empty children tuple.
OU_TREE: list[tuple[str, list]] = [
    ("Tier 0", [
        ("Domain Controllers", []),
        ("Tier0 Admins", []),
        ("Tier0 Servers", []),
        ("Tier0 Service Accounts", []),
    ]),
    ("Tier 1", [
        ("Servers", [
            ("Database Servers", []),
            ("Application Servers", []),
            ("File Servers", []),
            ("Mail Servers", []),
            ("Web Servers", []),
            ("Backup Servers", []),
            ("SCCM Servers", []),
            ("Certificate Servers", []),
        ]),
        ("Tier1 Admins", []),
        ("Tier1 Service Accounts", []),
    ]),
    ("Tier 2", [
        ("Workstations", [
            ("HQ Workstations", []),
            ("Branch Workstations", []),
            ("Developer Workstations", []),
            ("Kiosk Terminals", []),
        ]),
        ("Tier2 Admins", []),
    ]),
    ("Corporate Users", [
        ("IT Department", []),
        ("Finance", []),
        ("Human Resources", []),
        ("Legal", []),
        ("Operations", []),
        ("Marketing", []),
        ("Executives", []),
    ]),
    ("Groups", [
        ("Security Groups", []),
        ("Distribution Groups", []),
        ("Role Groups", []),
        ("Application Groups", []),
    ]),
    ("Service Accounts", [
        ("SQL Service Accounts", []),
        ("Web Service Accounts", []),
        ("Backup Service Accounts", []),
        ("Monitoring Service Accounts", []),
    ]),
    ("Disabled Accounts", []),
    ("Staging", []),
]

# OUs whose blocksinheritance flag must be True (tier isolation).
BLOCKS_INHERITANCE_NAMES: frozenset[str] = frozenset({"Tier 0"})

# Fixed base timestamp so reproducibility holds across runs. Child OUs are
# offset by 60s increments so they don't share an identical whencreated value.
_OU_WHENCREATED_BASE = 1_600_000_000  # 2020-09-13 UTC


def _dn_for(name: str, parent_dn: str) -> str:
    return f"OU={name},{parent_dn}"


def _domain_dn() -> str:
    return f"DC={config.NETBIOS_NAME},DC=LOCAL"


def _build_properties(
    name: str,
    dn: str,
    blocks_inheritance: bool,
    whencreated: int,
) -> dict:
    return {
        "domain": config.DOMAIN_NAME,
        "name": f"{name.upper()}@{config.DOMAIN_NAME}",
        "distinguishedname": dn,
        "domainsid": config.DOMAIN_SID,
        "description": None,
        "whencreated": whencreated,
        "blocksinheritance": blocks_inheritance,
    }


def _add_ou(
    store: ObjectStore,
    sid_mgr: SIDManager,
    name: str,
    parent_dn: str,
    parent_identifier: str,
    parent_type: str,
    timestamp: int,
) -> ADObject:
    dn = _dn_for(name, parent_dn)
    guid = sid_mgr.new_guid()
    blocks = name in BLOCKS_INHERITANCE_NAMES
    obj = ADObject(
        object_identifier=guid,
        object_type="OU",
        properties=_build_properties(name, dn, blocks, timestamp),
        aces=[],
        contained_by={
            "ObjectIdentifier": parent_identifier,
            "ObjectType": parent_type,
        },
        child_objects=[],   # wired later
        links=[],           # wired by relationships/gpo_links.py
        extra={
            "GPOChanges": {
                "LocalAdmins": [],
                "RemoteDesktopUsers": [],
                "DcomUsers": [],
                "PSRemoteUsers": [],
                "AffectedComputers": [],
            },
        },
    )
    store.add(obj)
    store.register_ou(obj, dn)
    return obj


def _walk(
    store: ObjectStore,
    sid_mgr: SIDManager,
    nodes: list[tuple[str, list]],
    parent_dn: str,
    parent_identifier: str,
    parent_type: str,
    counter: list[int],
) -> None:
    """Depth-first build of the OU tree."""
    for name, children in nodes:
        counter[0] += 1
        timestamp = _OU_WHENCREATED_BASE + counter[0] * 60
        ou = _add_ou(
            store,
            sid_mgr,
            name=name,
            parent_dn=parent_dn,
            parent_identifier=parent_identifier,
            parent_type=parent_type,
            timestamp=timestamp,
        )
        if children:
            _walk(
                store,
                sid_mgr,
                nodes=children,
                parent_dn=ou.properties["distinguishedname"],
                parent_identifier=ou.object_identifier,
                parent_type="OU",
                counter=counter,
            )


def generate(store: ObjectStore, sid_mgr: SIDManager, faker: Faker) -> None:
    """Populate the store with the full OU tree."""
    domain_dn = _domain_dn()
    counter = [0]
    _walk(
        store,
        sid_mgr,
        nodes=OU_TREE,
        parent_dn=domain_dn,
        parent_identifier=config.DOMAIN_SID,
        parent_type="Domain",
        counter=counter,
    )
