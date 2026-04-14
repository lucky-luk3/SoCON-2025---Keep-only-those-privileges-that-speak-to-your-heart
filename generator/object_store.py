"""Central in-memory graph of all generated AD objects.

Every generator / relationship / attack-path module reads and writes into this
store. Objects are keyed by their ObjectIdentifier (SID for principals,
GUID for OUs / GPOs / containers) so cross-module references are cheap.

See generator-specs/00-architecture-overview.md § Internal Data Model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Optional


@dataclass
class ADObject:
    """Uniform in-memory representation of every AD object.

    Type-specific fields (members, child_objects, sessions, ...) are left as
    None on objects that don't need them so the serializer can omit them.
    """

    object_identifier: str                     # SID (users/computers/groups) or GUID (OUs/GPOs/containers)
    object_type: str                           # "User", "Computer", "Group", "OU", "GPO", "Container", "Domain"
    properties: dict = field(default_factory=dict)
    aces: list[dict] = field(default_factory=list)
    contained_by: Optional[dict] = None        # Parent OU / container reference

    # ---- Type-specific fields (None when not applicable) ----
    members: Optional[list[dict]] = None        # Groups only: Members array
    child_objects: Optional[list[dict]] = None  # OUs / containers only: ChildObjects
    links: Optional[list[dict]] = None          # OUs / domains only: GPO links
    sessions: Optional[dict] = None             # Computers only: Sessions / PrivilegedSessions / RegistrySessions
    local_groups: Optional[list[dict]] = None   # Computers only: LocalGroups

    # Free-form bucket for type-specific or not-yet-specified fields so a later
    # module can stash e.g. HasSIDHistory, SPNs, GPCFileSysPath, etc. without
    # needing a schema change.
    extra: dict = field(default_factory=dict)


class ObjectStore:
    """Dictionary-backed collection of ADObject instances.

    Lookup by ObjectIdentifier is O(1); iteration in insertion order.

    Structural generators (domain / ous / containers / gpos) additionally
    register their objects on typed side-indexes so that later phases can
    resolve e.g. a GPO by its display name without scanning every object.
    """

    def __init__(self) -> None:
        self._objects: dict[str, ADObject] = {}

        # Side-indexes populated by the structural generators. Kept as regular
        # attributes so consumers can do `store.domain.properties[...]` and
        # `for ou in store.ous.values(): ...` without a second lookup.
        self.domain: Optional[ADObject] = None
        self.ous: dict[str, ADObject] = {}
        self.containers: dict[str, ADObject] = {}
        self.gpos: dict[str, ADObject] = {}

        # Secondary indexes for name-based lookup. DNs and display names are
        # stored uppercased / lowercased respectively so callers don't have to
        # worry about casing.
        self._ou_dn_index: dict[str, str] = {}           # DN (upper) -> GUID
        self._gpo_name_index: dict[str, str] = {}        # display name (lower) -> GUID

    # ---- Insertion ----
    def add(self, obj: ADObject) -> ADObject:
        """Insert an ADObject; raises if the identifier is already present."""
        if obj.object_identifier in self._objects:
            raise KeyError(
                f"ObjectIdentifier '{obj.object_identifier}' already in store "
                f"(existing type={self._objects[obj.object_identifier].object_type}, "
                f"new type={obj.object_type})."
            )
        self._objects[obj.object_identifier] = obj
        return obj

    # ---- Lookup ----
    def get(self, object_identifier: str) -> ADObject:
        """Return the object with the given identifier; raises KeyError."""
        return self._objects[object_identifier]

    def find(self, object_identifier: str) -> Optional[ADObject]:
        """Return the object or None if absent."""
        return self._objects.get(object_identifier)

    def __contains__(self, object_identifier: object) -> bool:
        return object_identifier in self._objects

    def __len__(self) -> int:
        return len(self._objects)

    def __iter__(self) -> Iterator[ADObject]:
        return iter(self._objects.values())

    # ---- Bulk queries ----
    def by_type(self, object_type: str) -> list[ADObject]:
        """Return all objects of the given SharpHound type."""
        return [o for o in self._objects.values() if o.object_type == object_type]

    def counts(self) -> dict[str, int]:
        """Return {object_type: count} across the store."""
        totals: dict[str, int] = {}
        for obj in self._objects.values():
            totals[obj.object_type] = totals.get(obj.object_type, 0) + 1
        return totals

    # ---- Structural side-index registration ----
    def register_ou(self, obj: ADObject, distinguished_name: str) -> None:
        """Side-index an already-`add()`-ed OU by GUID and DN.

        DN lookup is case-insensitive; we normalize to upper case.
        """
        self.ous[obj.object_identifier] = obj
        self._ou_dn_index[distinguished_name.upper()] = obj.object_identifier

    def register_container(self, obj: ADObject) -> None:
        """Side-index an already-`add()`-ed Container by GUID."""
        self.containers[obj.object_identifier] = obj

    def register_gpo(self, obj: ADObject, display_name: str) -> None:
        """Side-index an already-`add()`-ed GPO by GUID and display name.

        Display name lookup is case-insensitive; we normalize to lower case.
        """
        self.gpos[obj.object_identifier] = obj
        self._gpo_name_index[display_name.lower()] = obj.object_identifier

    # ---- Structural lookup helpers ----
    def ou_by_dn(self, distinguished_name: str) -> Optional[ADObject]:
        """Return the OU whose DN matches (case-insensitive) or None."""
        guid = self._ou_dn_index.get(distinguished_name.upper())
        return self._objects.get(guid) if guid else None

    def gpo_by_name(self, display_name: str) -> Optional[ADObject]:
        """Return the GPO whose display name matches (case-insensitive)."""
        guid = self._gpo_name_index.get(display_name.lower())
        return self._objects.get(guid) if guid else None
