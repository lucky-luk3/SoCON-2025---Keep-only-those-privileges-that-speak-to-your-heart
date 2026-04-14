"""Tests for the structural generators (domain, OUs, containers, GPOs).

Covers generator-specs/02-module-object-generators.md:
- Object counts per type
- OU tree parent/child chain is correct
- store.gpo_by_name("GPO-SEC-AuditPolicy") resolves
- blocksinheritance=True on OU=Tier 0
- Containers and domain have expected fields
"""

from __future__ import annotations

import pytest
from faker import Faker

from generator import config
from generator.generators import containers, domain, gpos, ous
from generator.generators.containers import CONTAINER_SPECS
from generator.generators.gpos import BASELINE_GPOS, NAMED_GPOS
from generator.generators.ous import OU_TREE
from generator.object_store import ObjectStore
from generator.sid_manager import SIDManager


# ---------- Fixtures ----------
@pytest.fixture
def populated_store() -> ObjectStore:
    store = ObjectStore()
    sid_mgr = SIDManager()
    faker = Faker()
    faker.seed_instance(config.DEFAULT_SEED)
    domain.generate(store, sid_mgr, faker)
    ous.generate(store, sid_mgr, faker)
    containers.generate(store, sid_mgr, faker)
    gpos.generate(store, sid_mgr, faker)
    return store


def _count_tree(nodes) -> int:
    total = 0
    for _name, children in nodes:
        total += 1
        total += _count_tree(children)
    return total


EXPECTED_OU_COUNT = _count_tree(OU_TREE)
EXPECTED_CONTAINER_COUNT = len(CONTAINER_SPECS)
EXPECTED_GPO_COUNT = len(NAMED_GPOS) + len(BASELINE_GPOS)


# ---------- Object count invariants ----------
def test_domain_count(populated_store: ObjectStore):
    assert len(populated_store.by_type("Domain")) == 1
    assert populated_store.domain is not None
    assert populated_store.domain.object_identifier == config.DOMAIN_SID


def test_ou_count_matches_spec_tree(populated_store: ObjectStore):
    # Spec calls for the full tree; recount from OU_TREE so any future edit to
    # the tree keeps this test honest.
    assert len(populated_store.by_type("OU")) == EXPECTED_OU_COUNT
    assert len(populated_store.ous) == EXPECTED_OU_COUNT


def test_container_count(populated_store: ObjectStore):
    assert len(populated_store.by_type("Container")) == EXPECTED_CONTAINER_COUNT
    assert len(populated_store.containers) == EXPECTED_CONTAINER_COUNT


def test_gpo_count(populated_store: ObjectStore):
    # 9 named + 16 baseline = 25 ~ spec target
    assert EXPECTED_GPO_COUNT == 25
    assert len(populated_store.by_type("GPO")) == EXPECTED_GPO_COUNT


def test_total_store_size(populated_store: ObjectStore):
    assert len(populated_store) == (
        1 + EXPECTED_OU_COUNT + EXPECTED_CONTAINER_COUNT + EXPECTED_GPO_COUNT
    )


# ---------- Domain properties ----------
def test_domain_properties_match_config(populated_store: ObjectStore):
    props = populated_store.domain.properties
    settings = config.DOMAIN_SETTINGS
    assert props["domain"] == config.DOMAIN_NAME
    assert props["name"] == config.DOMAIN_NAME
    assert props["distinguishedname"] == f"DC={config.NETBIOS_NAME},DC=LOCAL"
    assert props["domainsid"] == config.DOMAIN_SID
    assert props["machineaccountquota"] == settings["machineaccountquota"]
    assert props["minpwdlength"] == settings["minpwdlength"]
    assert props["functionallevel"] == settings["functionallevel"]
    assert props["collected"] is True


def test_domain_object_has_empty_placeholders(populated_store: ObjectStore):
    dom = populated_store.domain
    assert dom.aces == []
    assert dom.child_objects == []
    assert dom.links == []


# ---------- OU tree ----------
def _dn(*parts: str) -> str:
    return ",".join(parts) + f",DC={config.NETBIOS_NAME},DC=LOCAL"


def test_ou_tier0_blocks_inheritance(populated_store: ObjectStore):
    tier0 = populated_store.ou_by_dn(_dn("OU=Tier 0"))
    assert tier0 is not None
    assert tier0.properties["blocksinheritance"] is True


def test_other_tier_ous_do_not_block_inheritance(populated_store: ObjectStore):
    for top in ("Tier 1", "Tier 2", "Corporate Users", "Groups",
                "Service Accounts", "Disabled Accounts", "Staging"):
        ou = populated_store.ou_by_dn(_dn(f"OU={top}"))
        assert ou is not None, top
        assert ou.properties["blocksinheritance"] is False, top


def test_ou_contained_by_points_at_domain_for_top_level(populated_store: ObjectStore):
    top_level_names = [name for name, _children in OU_TREE]
    for name in top_level_names:
        ou = populated_store.ou_by_dn(_dn(f"OU={name}"))
        assert ou is not None
        assert ou.contained_by == {
            "ObjectIdentifier": config.DOMAIN_SID,
            "ObjectType": "Domain",
        }


def test_ou_parent_child_chain_depth_three(populated_store: ObjectStore):
    # Tier 1 -> Servers -> Database Servers is the canonical 3-level chain.
    tier1 = populated_store.ou_by_dn(_dn("OU=Tier 1"))
    servers = populated_store.ou_by_dn(_dn("OU=Servers", "OU=Tier 1"))
    dbs = populated_store.ou_by_dn(
        _dn("OU=Database Servers", "OU=Servers", "OU=Tier 1")
    )

    assert tier1 and servers and dbs

    assert tier1.contained_by["ObjectType"] == "Domain"
    assert servers.contained_by == {
        "ObjectIdentifier": tier1.object_identifier,
        "ObjectType": "OU",
    }
    assert dbs.contained_by == {
        "ObjectIdentifier": servers.object_identifier,
        "ObjectType": "OU",
    }


def test_ou_parent_child_chain_tier2_workstations(populated_store: ObjectStore):
    tier2 = populated_store.ou_by_dn(_dn("OU=Tier 2"))
    wks = populated_store.ou_by_dn(_dn("OU=Workstations", "OU=Tier 2"))
    kiosks = populated_store.ou_by_dn(
        _dn("OU=Kiosk Terminals", "OU=Workstations", "OU=Tier 2")
    )
    assert tier2 and wks and kiosks
    assert wks.contained_by["ObjectIdentifier"] == tier2.object_identifier
    assert kiosks.contained_by["ObjectIdentifier"] == wks.object_identifier


def test_ou_by_dn_is_case_insensitive(populated_store: ObjectStore):
    upper = populated_store.ou_by_dn(
        f"ou=finance,ou=corporate users,dc={config.NETBIOS_NAME},dc=local"
    )
    lower = populated_store.ou_by_dn(
        _dn("OU=Finance", "OU=Corporate Users")
    )
    assert upper is not None
    assert upper is lower


def test_every_ou_has_unique_guid(populated_store: ObjectStore):
    guids = [o.object_identifier for o in populated_store.by_type("OU")]
    assert len(guids) == len(set(guids))


def test_ou_properties_shape(populated_store: ObjectStore):
    ou = populated_store.ou_by_dn(_dn("OU=Finance", "OU=Corporate Users"))
    assert ou is not None
    assert ou.properties["name"] == f"FINANCE@{config.DOMAIN_NAME}"
    assert ou.properties["domain"] == config.DOMAIN_NAME
    assert ou.properties["domainsid"] == config.DOMAIN_SID
    assert ou.aces == []
    assert ou.links == []
    assert ou.child_objects == []


# ---------- Containers ----------
def test_all_expected_containers_exist(populated_store: ObjectStore):
    dns = {c.properties["distinguishedname"] for c in populated_store.containers.values()}
    domain_dn = f"DC={config.NETBIOS_NAME},DC=LOCAL"
    assert f"CN=Users,{domain_dn}" in dns
    assert f"CN=Computers,{domain_dn}" in dns
    assert f"CN=Builtin,{domain_dn}" in dns
    assert f"CN=System,{domain_dn}" in dns
    assert f"CN=Policies,CN=System,{domain_dn}" in dns
    assert f"CN=NTDS Quotas,{domain_dn}" in dns
    assert f"CN=Program Data,{domain_dn}" in dns
    assert f"CN=Managed Service Accounts,{domain_dn}" in dns


def test_containers_have_unique_guids(populated_store: ObjectStore):
    guids = [c.object_identifier for c in populated_store.containers.values()]
    assert len(guids) == len(set(guids))


# ---------- GPOs ----------
def test_gpo_by_name_resolves_named_attack_path_gpo(populated_store: ObjectStore):
    gpo = populated_store.gpo_by_name("GPO-SEC-AuditPolicy")
    assert gpo is not None
    assert gpo.object_type == "GPO"
    assert gpo.extra["display_name"] == "GPO-SEC-AuditPolicy"


def test_gpo_by_name_is_case_insensitive(populated_store: ObjectStore):
    upper = populated_store.gpo_by_name("gpo-sec-auditpolicy")
    lower = populated_store.gpo_by_name("GPO-SEC-AuditPolicy")
    assert upper is not None
    assert upper is lower


def test_all_named_gpos_are_resolvable(populated_store: ObjectStore):
    for name in NAMED_GPOS:
        assert populated_store.gpo_by_name(name) is not None, name


def test_all_baseline_gpos_are_resolvable(populated_store: ObjectStore):
    for name in BASELINE_GPOS:
        assert populated_store.gpo_by_name(name) is not None, name


def test_named_gpos_have_deterministic_guids():
    # Two independent runs must produce the same GUID for the same named GPO.
    def _named_guid_map() -> dict[str, str]:
        store = ObjectStore()
        sid_mgr = SIDManager()
        faker = Faker()
        faker.seed_instance(config.DEFAULT_SEED)
        gpos.generate(store, sid_mgr, faker)
        return {
            gpo.extra["display_name"]: gpo.object_identifier
            for gpo in store.gpos.values()
            if gpo.extra["display_name"] in NAMED_GPOS
        }

    first = _named_guid_map()
    second = _named_guid_map()
    assert first == second
    # Sanity: we really did get all 9.
    assert set(first) == set(NAMED_GPOS)


def test_gpo_properties_carry_gpcpath(populated_store: ObjectStore):
    gpo = populated_store.gpo_by_name("GPO-SEC-AuditPolicy")
    assert gpo is not None
    expected_guid = gpo.object_identifier
    assert gpo.properties["gpcpath"] == (
        f"\\\\{config.DOMAIN_NAME}\\SYSVOL\\{config.DOMAIN_NAME}"
        f"\\POLICIES\\{{{expected_guid}}}"
    )
    assert gpo.properties["distinguishedname"] == (
        f"CN={{{expected_guid}}},CN=Policies,CN=System,"
        f"DC={config.NETBIOS_NAME},DC=LOCAL"
    )


def test_gpos_have_no_containedby_per_spec(populated_store: ObjectStore):
    for gpo in populated_store.gpos.values():
        assert gpo.contained_by is None


def test_gpo_aces_left_empty_for_later_prompts(populated_store: ObjectStore):
    for gpo in populated_store.gpos.values():
        assert gpo.aces == []
