# 05 - Module: `serializer/` (SharpHound JSON Output)

## Purpose

The `serializer/` package converts the fully-populated `ObjectStore` into the 7 SharpHound v2 JSON files that BloodHound Community Edition can ingest. This module owns the final schema shape and is the only place where SharpHound-specific serialization details (meta block, file naming, RFC-compliant JSON) live.

Source of truth: `dataset-strategy/04-sharphound-output-mapping.md` and the reference samples in `mylab/`.

---

## Output Files

Every run produces these 7 files in the output directory:

| File | Source Collection | Record Count |
|---|---|---|
| `<TIMESTAMP>_domains.json`    | `store.domain`      | 1 |
| `<TIMESTAMP>_ous.json`        | `store.ous`         | ~40 |
| `<TIMESTAMP>_containers.json` | `store.containers`  | ~15 |
| `<TIMESTAMP>_gpos.json`       | `store.gpos`        | ~25 |
| `<TIMESTAMP>_groups.json`     | `store.groups`      | ~350 |
| `<TIMESTAMP>_users.json`      | `store.users`       | ~2,700 |
| `<TIMESTAMP>_computers.json`  | `store.computers`   | ~3,200 |

`<TIMESTAMP>` is `YYYYMMDDHHMMSS` from either `--seed` (derived) or the current UTC time.

---

## Top-Level Envelope

Every file must have the exact top-level shape produced by SharpHound v2.6.x:

```json
{
  "data": [ ...array of objects... ],
  "meta": {
    "methods": 7107563,
    "type": "users",
    "count": 2700,
    "version": 6,
    "collectorversion": "2.6.1.0"
  }
}
```

| Field | Source | Notes |
|---|---|---|
| `data` | serialized ADObject records | Order deterministic: sorted by ObjectIdentifier |
| `meta.methods` | constant `7107563` | SharpHound collection bitmask -- matches reference |
| `meta.type` | one of `users`, `groups`, `computers`, `domains`, `gpos`, `ous`, `containers` | |
| `meta.count` | `len(data)` | |
| `meta.version` | constant `6` | SharpHound v2 format version |
| `meta.collectorversion` | constant `"2.6.1.0"` | Matches the collector in `mylab/` |

---

## `serializer/schema_templates.py`

Provides pure functions that convert an `ADObject` to the exact JSON shape for its file type. Each function matches the schemas in `dataset-strategy/04-sharphound-output-mapping.md`.

```python
def user_to_json(obj: ADObject) -> dict: ...
def computer_to_json(obj: ADObject) -> dict: ...
def group_to_json(obj: ADObject) -> dict: ...
def ou_to_json(obj: ADObject) -> dict: ...
def gpo_to_json(obj: ADObject) -> dict: ...
def container_to_json(obj: ADObject) -> dict: ...
def domain_to_json(obj: ADObject) -> dict: ...
```

### Key Shape Rules (Per Object Type)

#### Users
- `Properties.name` is `<SAMACCOUNTNAME>@MERIDIAN.LOCAL` (upper-case)
- `Properties.samaccountname` is lower-case
- `useraccountcontrol` bitwise-composed from enabled, pwdneverexpires, passwordnotreqd, dontreqpreauth, unconstraineddelegation, trustedtoauth, smartcardrequired
- `Aces` sorted by `(PrincipalSID, RightName)` for determinism
- `Properties.hasspn` derived from `len(serviceprincipalnames) > 0`
- Timestamps as Unix epoch integers

#### Computers
- `Properties.name` is `<HOSTNAME>.MERIDIAN.LOCAL`
- `Properties.samaccountname` is `<HOSTNAME>$`
- `Sessions`, `PrivilegedSessions`, `RegistrySessions` always include `Collected: true`, `FailureReason: null`
- `LocalGroups` order: `Administrators`, `Remote Desktop Users`, `Distributed COM Users`, `Remote Management Users` (matches SharpHound collector order)
- DC-specific fields (`DCRegistryData`, `IsDC`) set correctly

#### Groups
- `Properties.name` upper-case `@MERIDIAN.LOCAL`
- `Members` sorted by `ObjectIdentifier`

#### Domain
- `ChildObjects` is the union of top-level OUs and containers
- `Links` contains GPOs linked at the domain root
- `InheritanceHashes` populated from the universal root ACEs (or empty if not computed)
- `Trusts` always `[]` (single-domain dataset)

#### GPOs
- `ObjectIdentifier` is the curly-brace GUID (e.g. `{31B2F340-016D-11D2-945F-00C04FB984F9}`) -- matches SharpHound output
- `ContainedBy: null` for all GPOs

#### OUs
- `ObjectIdentifier` is the OU GUID (no curly braces)
- `Links` arrays ordered by link order
- `ChildObjects` sorted for determinism

#### Containers
- `Properties.name` upper-case
- `ContainedBy` points to the domain object

---

## `serializer/sharphound_writer.py`

The top-level writer.

```python
class SharpHoundWriter:
    def __init__(self, output_dir: Path, timestamp: str) -> None: ...
    def write_all(self, store: ObjectStore) -> dict[str, Path]:
        """Write all 7 files. Returns map of type -> file path."""
    def write_users(self, users: Iterable[ADObject]) -> Path: ...
    def write_computers(self, computers: Iterable[ADObject]) -> Path: ...
    def write_groups(self, groups: Iterable[ADObject]) -> Path: ...
    def write_domains(self, domain: ADObject) -> Path: ...
    def write_gpos(self, gpos: Iterable[ADObject]) -> Path: ...
    def write_ous(self, ous: Iterable[ADObject]) -> Path: ...
    def write_containers(self, containers: Iterable[ADObject]) -> Path: ...
```

### Responsibilities

1. Sort each collection by `ObjectIdentifier` for deterministic output
2. Wrap the array in the `{ "data": [...], "meta": {...} }` envelope
3. Write UTF-8 JSON with **no** trailing newline, no BOM, no indentation (matches real SharpHound output)
4. Return the list of written file paths for downstream packaging

### Serialization Options

```python
JSON_DUMP_KWARGS = {
    "ensure_ascii": False,
    "separators": (",", ":"),   # Compact, like SharpHound
    "sort_keys": False,          # Preserve dict insertion order
}
```

Optional packaging helper:

```python
def package_zip(files: list[Path], out_zip: Path) -> Path:
    """Create a BloodHound-ingestible zip archive of all 7 JSON files."""
```

---

## Cross-File Consistency Guarantees

Before writing, the serializer performs these consistency checks:

1. **Every SID referenced in any ACE exists as either a principal in another file or is a well-known SID.**
2. **Every `ContainedBy` reference points to an existing OU / container / domain.**
3. **Every `Members` entry points to an existing user / group / computer.**
4. **Every `Links[].GUID` in OUs / domain matches an existing GPO GUID.**
5. **Every `Sessions.Results[].UserSID` points to an existing user.**
6. **Every `LocalGroups.Results[].ObjectIdentifier` points to an existing principal.**
7. **`meta.count` equals `len(data)` for every file.**

On failure, the writer raises `InconsistentStoreError` with the offending SID / GUID and the source/target object type. The writer never emits partial or broken output.

---

## Formatting Fidelity Checklist

Comparing generator output vs. real SharpHound collection in `mylab/`:

- [ ] Top-level keys order: `data`, `meta`
- [ ] Every `Aces` entry has `PrincipalSID`, `PrincipalType`, `RightName`, `IsInherited`, `InheritanceHash`
- [ ] `PrincipalType` capitalized: `Group`, `User`, `Computer`
- [ ] Built-in local groups use domain-prefixed SIDs (`MERIDIAN.LOCAL-S-1-5-32-544`)
- [ ] `Properties.name` always upper-case + `@MERIDIAN.LOCAL`
- [ ] `Properties.distinguishedname` casing matches: SAM/OU/DC upper-case in real samples
- [ ] `collectorversion` string matches a real SharpHound release (`2.6.1.0`)
- [ ] `whencreated`, `lastlogon`, `pwdlastset` as Unix timestamps (integer seconds)
- [ ] Arrays that collection did not fetch still appear as `[]` (not `null`)

---

## Testing

1. Round-trip test: generate -> ingest into BloodHound CE -> query for each of the 51 attack paths -> verify all paths return results.
2. Schema test: compare generator output against `mylab/` samples key-by-key; every key present in reference data is also present in generator output.
3. Determinism test: run with `--seed 42` twice -- output is byte-identical.

---

## Cross-References

- SharpHound JSON schemas: `dataset-strategy/04-sharphound-output-mapping.md`
- Reference samples: `mylab/20250316212118_*.json`
- Internal data model: `generator-specs/00-architecture-overview.md` § Internal Data Model
