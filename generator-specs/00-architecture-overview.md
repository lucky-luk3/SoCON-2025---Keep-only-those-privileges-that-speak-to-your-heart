# 00 - Dataset Generator: Architecture Overview

## Purpose

This document describes the architecture of the Python script that generates a synthetic Active Directory dataset in SharpHound v2 JSON format. The dataset simulates Meridian International Bank (MIB) and embeds 51 attack paths, 18 misconfiguration categories, 6 choke points, and 7 multi-path IT admins -- all designed for blue team training and attack path analysis tool testing.

The generator reads from the strategy defined in `dataset-strategy/` (docs 00-05) and produces the 7 JSON files that BloodHound Community Edition can ingest directly.

---

## Project Structure

```
meridian-dataset-generator/
│
├── main.py                       # Entry point and orchestrator
├── config.py                     # Constants, domain profile, SID ranges, naming conventions
├── sid_manager.py                # SID allocation and cross-file consistency
│
├── generators/                   # Object creation modules
│   ├── __init__.py
│   ├── domain.py                 # Domain object (1 object)
│   ├── ous.py                    # Organizational Units (~40 objects)
│   ├── containers.py             # CN containers (~15 objects)
│   ├── gpos.py                   # Group Policy Objects (~25 objects)
│   ├── users.py                  # User accounts (~2,700 objects)
│   ├── computers.py              # Computer accounts (~3,200 objects)
│   └── groups.py                 # Security/distribution/role groups (~350 objects)
│
├── relationships/                # Relationship wiring modules
│   ├── __init__.py
│   ├── memberships.py            # Group membership (MemberOf edges)
│   ├── acls.py                   # ACL entries (Aces arrays on all objects)
│   ├── sessions.py               # User sessions on computers (HasSession)
│   ├── local_groups.py           # Local admin, RDP, DCOM, PSRemote assignments
│   ├── delegation.py             # Unconstrained, constrained, RBCD delegation
│   └── gpo_links.py              # GPO-to-OU links and ChildObjects wiring
│
├── attack_paths/                 # Attack path injection
│   ├── __init__.py
│   ├── registry.py               # Attack path registry and dependency resolver
│   ├── kerberoasting.py          # Category A: Kerberoasting chains (2 paths)
│   ├── acl_abuse.py              # Category B: ACL abuse chains (4 paths)
│   ├── delegation_abuse.py       # Category C: Delegation abuse (3 paths)
│   ├── group_nesting.py          # Category D: Group nesting abuse (2 paths)
│   ├── adcs.py                   # Category E: AD CS abuse (2 paths)
│   ├── session_harvesting.py     # Category F: Session harvesting (2 paths)
│   ├── dcsync.py                 # Category G: DCSync / Replication (2 paths)
│   ├── gpo_abuse.py              # Category H: GPO abuse (8 paths)
│   ├── trusts_sidhistory.py      # Category I: Trusts / SIDHistory (1 path)
│   ├── laps_abuse.py             # Category J: LAPS abuse (1 path)
│   ├── shadow_admins.py          # Category K: Shadow admins (2 paths)
│   ├── object_control.py         # Category L: Object control without DA (11 paths)
│   ├── service_account_blast.py  # Category M: Service account blast radius (3 paths)
│   └── convergent_paths.py       # Category N: Convergent / choke point paths (9 paths)
│
├── serializer/                   # Output formatting
│   ├── __init__.py
│   ├── sharphound_writer.py      # Main writer that produces all 7 JSON files
│   └── schema_templates.py       # SharpHound v2 JSON object templates
│
├── validator/                    # Post-generation validation
│   ├── __init__.py
│   ├── path_checker.py           # Verify all 51 attack paths are traversable
│   ├── schema_validator.py       # Validate output against SharpHound v2 schema
│   └── stats_reporter.py         # Generate summary statistics report
│
├── data/                         # Static data files
│   ├── first_names.txt           # Realistic first name pool (or use faker)
│   ├── last_names.txt            # Realistic last name pool (or use faker)
│   └── department_titles.json    # Job titles by department
│
├── requirements.txt              # Python dependencies
└── README.md                     # Usage instructions
```

---

## Dependencies

| Package | Purpose | Required |
|---|---|---|
| `faker` | Realistic name and data generation | Yes |
| `networkx` | Internal graph model for path validation | Yes |
| `pyyaml` | Optional YAML config loading | Optional |
| `jsonschema` | Output validation against SharpHound schema | Optional |

**Minimum Python version**: 3.10+ (for `match`/`case` and modern type hints)

---

## Data Flow

```
                    ┌─────────────┐
                    │  config.py  │
                    │  (domain    │
                    │   profile,  │
                    │   SID plan) │
                    └──────┬──────┘
                           │
                           v
              ┌────────────────────────┐
              │      main.py           │
              │  (orchestrator)        │
              └────┬───┬───┬───┬──────┘
                   │   │   │   │
          ┌────────┘   │   │   └────────┐
          v            v   v            v
   ┌──────────┐  ┌─────────────┐  ┌──────────┐
   │generators│  │relationships│  │attack_    │
   │  (create │  │  (wire      │  │  paths    │
   │  objects)│  │  baseline)  │  │  (inject) │
   └────┬─────┘  └──────┬──────┘  └─────┬────┘
        │               │               │
        └───────┬───────┘───────────────┘
                │
                v
        ┌───────────────┐
        │  serializer   │
        │  (write JSON) │
        └───────┬───────┘
                │
                v
        ┌───────────────┐
        │  validator    │
        │  (verify all  │
        │  51 paths)    │
        └───────────────┘
                │
                v
        7 SharpHound v2 JSON files
```

---

## Execution Phases

The generator runs in **5 sequential phases**, matching the data generation strategy from `dataset-strategy/04-sharphound-output-mapping.md`:

| Phase | Module(s) | Description |
|---|---|---|
| **Phase 1: Skeleton** | `generators/domain.py`, `generators/ous.py`, `generators/containers.py`, `generators/gpos.py` | Create domain, OU tree, containers, GPOs with GUIDs. Wire GPO links to OUs. |
| **Phase 2: Population** | `generators/users.py`, `generators/computers.py`, `generators/groups.py` | Generate ~6,250 bulk objects with realistic names, properties, and OU placement. |
| **Phase 3: Baseline** | `relationships/memberships.py`, `relationships/acls.py`, `relationships/sessions.py`, `relationships/local_groups.py`, `relationships/delegation.py`, `relationships/gpo_links.py` | Wire the "correct" ~95% of relationships: group memberships, default ACLs, tier-appropriate sessions, local admin assignments. |
| **Phase 4: Injection** | `attack_paths/*.py` | Layer the 51 attack paths and 18 misconfiguration categories on top of the baseline. Each attack path module registers its required objects, ACEs, sessions, and group memberships. |
| **Phase 5: Output** | `serializer/sharphound_writer.py`, `validator/path_checker.py` | Serialize the internal graph to 7 JSON files. Validate all attack paths are traversable. Report statistics. |

---

## Internal Data Model

All objects are stored in a central **ObjectStore** (a dictionary-based graph), keyed by ObjectIdentifier (SID or GUID). Every object carries:

```python
@dataclass
class ADObject:
    object_identifier: str          # SID (users/computers/groups) or GUID (OUs/GPOs/containers)
    object_type: str                # "User", "Computer", "Group", "OU", "GPO", "Container", "Domain"
    properties: dict                # The Properties dict for SharpHound JSON
    aces: list[dict]                # ACE entries (Aces array)
    contained_by: dict | None       # Parent OU/container reference
    # Type-specific fields:
    members: list[dict] | None      # Groups only: Members array
    child_objects: list[dict] | None # OUs/containers only: ChildObjects
    links: list[dict] | None        # OUs/domains only: GPO links
    sessions: dict | None           # Computers only: Sessions/PrivilegedSessions/RegistrySessions
    local_groups: list[dict] | None # Computers only: LocalGroups
    # ... other type-specific fields
```

This model is designed so each module can modify objects in-place (add ACEs, add members, add sessions) without needing to know about other modules.

---

## Reproducibility

- The generator accepts a `--seed` argument (integer) to seed all random operations (`faker`, `random`, `uuid`)
- Same seed = identical output (byte-for-byte)
- Default seed: `20250316` (matching the SharpHound collection date format)

---

## Command-Line Interface

```bash
# Basic usage (default settings)
python main.py

# Custom output directory and seed
python main.py --output ./output --seed 42

# Adjust scale (for testing with smaller datasets)
python main.py --scale 0.1    # 10% of normal population

# Validation only (re-check existing output)
python main.py --validate-only ./output

# Verbose logging
python main.py --verbose
```

---

## Cross-References

| This Spec | Reads From |
|---|---|
| `01-module-config.md` | `dataset-strategy/01-company-profile-and-structure.md` |
| `02-module-object-generators.md` | `dataset-strategy/01`, `dataset-strategy/04` |
| `03-module-relationships.md` | `dataset-strategy/03`, `dataset-strategy/04` |
| `04-module-attack-paths.md` | `dataset-strategy/02`, `dataset-strategy/03`, `dataset-strategy/05` |
| `05-module-serializer.md` | `dataset-strategy/04` (SharpHound schema) |
| `06-module-validator.md` | `dataset-strategy/02` (all 51 paths) |
