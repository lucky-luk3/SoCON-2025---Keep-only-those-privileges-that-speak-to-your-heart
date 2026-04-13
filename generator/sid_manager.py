"""SID and GUID allocation for cross-file consistency.

Every user / computer / group / service account gets a unique RID from one
of the reserved ranges below. OUs / GPOs / containers get RFC 4122 GUIDs.
Built-in local groups (BUILTIN) use the domain-prefixed SharpHound format.

Source of truth: dataset-strategy/04-sharphound-output-mapping.md
                 § SID Assignment Plan.
"""

from __future__ import annotations

import uuid

# ---------- DOMAIN SID (duplicated here so this module has no circular import) ----------
# Kept in sync with config.DOMAIN_SID / config.DOMAIN_NAME; config re-exports
# the RID / well-known tables from this module.
DOMAIN_SID = "S-1-5-21-3218743100-2847519641-1740010845"
DOMAIN_NAME = "MERIDIAN.LOCAL"


# ---------- RID ALLOCATION RANGES ----------
RID_RANGES: dict[str, tuple[int, int]] = {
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


WELL_KNOWN_RIDS: dict[int, str] = {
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
BUILTIN_LOCAL_SIDS: dict[int, str] = {
    544: "Administrators",
    545: "Users",
    546: "Guests",
    551: "Backup Operators",
    555: "Remote Desktop Users",
    562: "Distributed COM Users",
    580: "Remote Management Users",
}


# ---------- ERROR CLASSES ----------
class SIDManagerError(Exception):
    """Base class for SID allocation errors."""


class RIDExhaustedError(SIDManagerError):
    """Raised when a category's RID range has been fully consumed.

    Signals that population counts in config.py exceed the reserved range.
    """

    def __init__(self, category: str):
        self.category = category
        super().__init__(
            f"RID range for category '{category}' is exhausted. "
            f"Increase the range in RID_RANGES or reduce the population count."
        )


class SIDCollisionError(SIDManagerError):
    """Raised when the same SID is requested twice.

    Signals a logic bug in an upstream module.
    """

    def __init__(self, sid: str):
        self.sid = sid
        super().__init__(f"SID collision detected: '{sid}' was already issued.")


class UnknownCategoryError(SIDManagerError):
    """Raised when an unknown RID category is requested."""

    def __init__(self, category: str):
        self.category = category
        super().__init__(
            f"Unknown RID category '{category}'. "
            f"Valid categories: {sorted(RID_RANGES.keys())}"
        )


# ---------- SID MANAGER ----------
class SIDManager:
    """Allocator for RIDs, SIDs, and GUIDs with collision detection."""

    def __init__(self, domain_sid: str = DOMAIN_SID, domain_name: str = DOMAIN_NAME):
        self.domain_sid = domain_sid
        self.domain_name = domain_name
        # Next free RID per category (inclusive start of each range).
        self._next_rid: dict[str, int] = {k: rng[0] for k, rng in RID_RANGES.items()}
        # Used RIDs -- seed with well-known ones to prevent re-issue.
        self._used_rids: set[int] = set(WELL_KNOWN_RIDS.keys())
        # Already-issued SIDs to catch explicit collisions.
        self._issued_sids: set[str] = set()
        # Per-category issuance counter for stats reporting.
        self._issued_per_category: dict[str, int] = {k: 0 for k in RID_RANGES}
        # Track allocated GUIDs to catch unlikely (but possible) duplicates.
        self._issued_guids: set[str] = set()

    # ---- RID / SID allocation ----
    def allocate_rid(self, category: str) -> int:
        """Return a fresh RID from the given category range."""
        if category not in RID_RANGES:
            raise UnknownCategoryError(category)

        low, high = RID_RANGES[category]
        rid = self._next_rid[category]

        # Skip any already-used RIDs (e.g. well-known) within the range.
        while rid <= high and rid in self._used_rids:
            rid += 1

        if rid > high:
            raise RIDExhaustedError(category)

        self._used_rids.add(rid)
        self._next_rid[category] = rid + 1
        self._issued_per_category[category] += 1
        return rid

    def build_sid(self, rid: int) -> str:
        """Return f"{self.domain_sid}-{rid}"."""
        return f"{self.domain_sid}-{rid}"

    def allocate_sid(self, category: str) -> str:
        """Allocate a RID in `category` and return the full SID."""
        rid = self.allocate_rid(category)
        sid = self.build_sid(rid)
        if sid in self._issued_sids:
            raise SIDCollisionError(sid)
        self._issued_sids.add(sid)
        return sid

    def builtin_local_sid(self, rid: int) -> str:
        """Return the domain-prefixed local SID.

        Example: builtin_local_sid(544) -> 'MERIDIAN.LOCAL-S-1-5-32-544'.
        """
        return f"{self.domain_name}-S-1-5-32-{rid}"

    # ---- GUID allocation ----
    def new_guid(self) -> str:
        """Return an uppercase RFC 4122 GUID for OUs / GPOs / containers."""
        guid = str(uuid.uuid4()).upper()
        if guid in self._issued_guids:
            # Practically impossible with uuid4; regenerate on the astronomically
            # rare collision so callers never see a duplicate.
            while guid in self._issued_guids:
                guid = str(uuid.uuid4()).upper()
        self._issued_guids.add(guid)
        return guid

    # ---- Reporting ----
    def stats(self) -> dict[str, int]:
        """Return per-category RID usage for the stats report."""
        return dict(self._issued_per_category)
