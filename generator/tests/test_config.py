"""Tests for generator.config.

Covers the config-side bullets from generator-specs/01 § Testing:
- Every RID_RANGES category starts above 1000 (no collision with well-known RIDs).
- The re-exported WELL_KNOWN_RIDS / BUILTIN_LOCAL_SIDS tables match sid_manager.
- Required constants from spec 01 are present and well-formed.
"""

from __future__ import annotations

import pytest

from generator import config, sid_manager


# ---------- RID / well-known table invariants ----------
def test_every_rid_range_starts_above_1000():
    """No category range may overlap the well-known RIDs (500-999)."""
    for category, (low, high) in config.RID_RANGES.items():
        assert low >= 1000, f"{category} start={low} overlaps well-known RIDs"
        assert high >= low, f"{category} high={high} < low={low}"


def test_rid_ranges_do_not_overlap_each_other():
    """Categories must be disjoint so allocations can't clash across pools."""
    sorted_ranges = sorted(config.RID_RANGES.items(), key=lambda kv: kv[1][0])
    for (a_name, (a_lo, a_hi)), (b_name, (b_lo, b_hi)) in zip(
        sorted_ranges, sorted_ranges[1:]
    ):
        assert a_hi < b_lo, f"{a_name} overlaps {b_name}"


def test_rid_ranges_re_exported_from_sid_manager():
    """config.RID_RANGES must be the same object as sid_manager.RID_RANGES."""
    assert config.RID_RANGES is sid_manager.RID_RANGES
    assert config.WELL_KNOWN_RIDS is sid_manager.WELL_KNOWN_RIDS
    assert config.BUILTIN_LOCAL_SIDS is sid_manager.BUILTIN_LOCAL_SIDS


def test_well_known_rids_present():
    """Spot-check the well-known RIDs the spec calls out explicitly."""
    assert config.WELL_KNOWN_RIDS[500] == "Administrator"
    assert config.WELL_KNOWN_RIDS[512] == "Domain Admins"
    assert config.WELL_KNOWN_RIDS[519] == "Enterprise Admins"
    assert config.WELL_KNOWN_RIDS[502] == "KRBTGT"


def test_builtin_local_sids_present():
    assert config.BUILTIN_LOCAL_SIDS[544] == "Administrators"
    assert config.BUILTIN_LOCAL_SIDS[555] == "Remote Desktop Users"


# ---------- Required constants from spec 01 ----------
def test_domain_profile_constants():
    assert config.DOMAIN_NAME == "MERIDIAN.LOCAL"
    assert config.DOMAIN_SID == "S-1-5-21-3218743100-2847519641-1740010845"
    assert config.NETBIOS_NAME == "MERIDIAN"
    assert config.FOREST_FUNCTIONAL_LEVEL == "2016"
    assert config.DOMAIN_FUNCTIONAL_LEVEL == "2016"


def test_company_profile_constants():
    assert config.COMPANY_NAME == "Meridian International Bank"
    assert config.COMPANY_SHORT == "MIB"
    assert config.EMAIL_DOMAIN == "meridianbank.com"
    assert config.INDUSTRY == "Financial services"


def test_sites_have_expected_keys():
    assert set(config.SITES) == {"HQ", "BR1", "BR2", "DR"}
    for site_key, site in config.SITES.items():
        assert "city" in site, f"site {site_key} missing 'city'"
        assert "description" in site, f"site {site_key} missing 'description'"


def test_departments_structure():
    expected = {"IT", "Finance", "Operations", "HR", "Legal", "Marketing", "Executives"}
    assert set(config.DEPARTMENTS) == expected
    for dept_name, dept in config.DEPARTMENTS.items():
        assert isinstance(dept["users"], int) and dept["users"] > 0
        assert isinstance(dept["ou"], str) and dept["ou"]


def test_user_patterns_have_required_keys():
    expected = {"standard", "tier2_adm", "tier1_adm", "tier0_adm",
                "service", "temp", "external"}
    assert set(config.USER_PATTERNS) == expected
    # Every pattern must be a format string containing at least one placeholder.
    for key, pattern in config.USER_PATTERNS.items():
        assert "{" in pattern and "}" in pattern, f"{key}: {pattern!r}"


def test_computer_patterns_have_required_keys():
    expected = {"dc", "ca", "sql", "oracle", "app", "web", "fileserver",
                "backup", "exchange", "sccm", "workstation", "developer",
                "kiosk", "dvlp", "mgmt"}
    assert set(config.COMPUTER_PATTERNS) == expected


def test_group_patterns_have_required_keys():
    expected = {"dept_users", "app_admins", "app_users", "server_admins",
                "ws_admins", "helpdesk", "vpn", "distribution", "role",
                "privileged"}
    assert set(config.GROUP_PATTERNS) == expected


def test_gpo_patterns_have_required_keys():
    assert set(config.GPO_PATTERNS) == {"tier", "security", "app"}


def test_domain_settings_shape():
    for key in (
        "machineaccountquota", "minpwdlength", "pwdhistorylength",
        "lockoutthreshold", "minpwdage", "maxpwdage", "lockoutduration",
        "pwdproperties", "functionallevel", "krbtgt_last_rotated",
    ):
        assert key in config.DOMAIN_SETTINGS, f"missing: {key}"


def test_laps_deployment_matrix():
    assert config.LAPS_DEPLOYED_ON == {"workstations": True, "servers": False}


def test_tier_constants():
    assert config.TIER_0 == "Tier 0"
    assert config.TIER_1 == "Tier 1"
    assert config.TIER_2 == "Tier 2"
    assert set(config.TIER_OU_PATHS) == {config.TIER_0, config.TIER_1, config.TIER_2}


def test_noise_ratios_sum_to_one():
    # Sanity: noise + misconfig should describe the whole population.
    total = config.NOISE_RATIO + config.MISCONFIG_RATIO
    assert total == pytest.approx(1.0)


def test_default_seed_present():
    assert isinstance(config.DEFAULT_SEED, int)


# ---------- Population counts ----------
def test_population_counts_are_positive_integers():
    for name in (
        "CONTRACTOR_COUNT", "SERVICE_ACCOUNT_COUNT", "DISABLED_ACCOUNT_COUNT",
        "TEMP_ACCOUNT_COUNT", "WORKSTATION_COUNT", "SERVER_COUNT", "DC_COUNT",
        "SECURITY_GROUP_COUNT", "DISTRIBUTION_GROUP_COUNT",
        "ROLE_GROUP_COUNT", "APPLICATION_GROUP_COUNT",
    ):
        value = getattr(config, name)
        assert isinstance(value, int) and value > 0, f"{name}={value!r}"


def test_external_vendors_present():
    for vendor in ("accenture", "cognizant", "infosys", "splunk", "paloalto"):
        assert vendor in config.EXTERNAL_VENDORS
