# 06 - Module: `validator/` (Post-Generation Quality Assurance)

## Purpose

The `validator/` package is the generator's safety net. After the `serializer/` writes the 7 JSON files, the validator proves (or disproves) three things:

1. **Traversability**: All 51 attack paths from `dataset-strategy/02` are reachable end-to-end in the generated graph.
2. **Schema correctness**: The JSON matches the SharpHound v2 schema closely enough for BloodHound CE to ingest without errors.
3. **Statistical realism**: Object counts, tier distribution, and noise ratios match the targets from `dataset-strategy/00`.

If any check fails, `main.py` exits with a non-zero status and a diagnostic report. This is what lets downstream work (publishing, ingesting into BloodHound) treat the output as trustworthy.

---

## Module Structure

```
validator/
├── __init__.py
├── path_checker.py       # Attack path traversal (51 paths)
├── schema_validator.py   # SharpHound v2 JSON structural checks
└── stats_reporter.py     # Counts, ratios, coverage matrix
```

Each module exposes a `run(...)` function that returns a `ValidationReport`:

```python
@dataclass
class Finding:
    severity: Literal["error", "warning", "info"]
    category: str           # "path", "schema", "stats"
    identifier: str         # path_id, file, stat_name
    message: str

@dataclass
class ValidationReport:
    findings: list[Finding]
    passed: bool            # True iff no "error" findings
    summary: dict           # Counts per severity and category
```

---

## `validator/path_checker.py`

### Responsibilities

1. Load the generated JSON files into an in-memory directed graph (`networkx.DiGraph`) that mirrors BloodHound's edge model.
2. For each of the 51 attack paths, traverse from the entry node to the objective and verify the expected edge sequence.
3. Report failures with the specific missing edge, node, or ACE.

### Edge Derivation (JSON -> graph)

The checker translates SharpHound JSON into BloodHound-style edges:

| Source | Field | Edge produced |
|---|---|---|
| Group | `Members[]` | `<member> --[MemberOf]--> <group>` |
| User/Computer | `Aces[]` with `RightName=X` | `<principal> --[X]--> <object>` |
| Computer | `Sessions.Results[]` | `<computer> --[HasSession]--> <user>` |
| Computer | `LocalGroups[Administrators].Results[]` | `<principal> --[AdminTo]--> <computer>` |
| Computer | `LocalGroups[Remote Desktop Users].Results[]` | `<principal> --[CanRDP]--> <computer>` |
| Computer | `LocalGroups[Distributed COM Users].Results[]` | `<principal> --[ExecuteDCOM]--> <computer>` |
| Computer | `LocalGroups[Remote Management Users].Results[]` | `<principal> --[CanPSRemote]--> <computer>` |
| Computer | `AllowedToDelegate[]` | `<computer> --[AllowedToDelegate]--> <spn-target>` |
| Computer | `AllowedToAct[]` | `<trusted> --[AllowedToAct]--> <computer>` (RBCD) |
| Computer | `unconstraineddelegation=True` | `<computer> --[UnconstrainedDelegation]--> <domain>` |
| OU / Domain | `Links[].GUID` | `<gpo> --[GPLink]--> <ou>` |
| OU / Container | `ChildObjects[]` | `<container> --[Contains]--> <child>` |
| User | `HasSIDHistory[]` | `<user> --[HasSIDHistory]--> <former-sid>` |

### Attack Path Registry

The checker pulls the list of 51 paths from `attack_paths/registry.py` and, for each path, stores a compact edge template:

```python
PATH_TEMPLATES = {
    "Kerberoast-SQL-to-DA": [
        ("j.patel",                        "MemberOf",          "GRP-Helpdesk-L1"),
        ("j.patel",                        "GenericAll",        "svc_sqlserver_reporting"),
        ("svc_sqlserver_reporting",        "MemberOf",          "GRP-Server-SQL-Admins"),
        ("GRP-Server-SQL-Admins",          "AdminTo",           "SQL-COREBANK-01"),
        ("SQL-COREBANK-01",                "HasSession",        "m.chen-t1adm"),
        ("m.chen-t1adm",                   "MemberOf",          "Domain Admins"),
    ],
    # ... all 51 paths
}
```

### Validation Function

```python
def check_all_paths(graph: nx.DiGraph, path_templates: dict) -> list[Finding]:
    findings = []
    for path_id, template in path_templates.items():
        for src, edge, dst in template:
            src_sid = resolve(src); dst_sid = resolve(dst)
            if not graph.has_edge(src_sid, dst_sid) or \
               edge not in graph[src_sid][dst_sid]["rights"]:
                findings.append(Finding(
                    severity="error",
                    category="path",
                    identifier=path_id,
                    message=f"Missing edge: {src} --[{edge}]--> {dst}",
                ))
    return findings
```

### Reachability Checks

Beyond direct-edge verification, the checker validates **logical reachability**:

1. From each path's entry node, can BloodHound's `shortestPath`-equivalent algorithm reach the objective?
2. For choke points (`dataset-strategy/05`), verify that multiple independent paths converge at the choke node.

```python
def check_reachability(graph, entry_sid, objective_sid, allowed_edges) -> bool: ...
```

---

## `validator/schema_validator.py`

### Responsibilities

1. Verify the top-level envelope (`data`, `meta`) for each file.
2. Verify each object has the mandatory keys listed in `dataset-strategy/04-sharphound-output-mapping.md`.
3. Verify field types (SIDs are strings, `whencreated` is int, booleans are booleans).
4. Verify cross-file referential integrity.

### Mandatory Keys Per File

| File | Record-level keys |
|---|---|
| `users.json` | `Properties`, `AllowedToDelegate`, `PrimaryGroupSID`, `HasSIDHistory`, `SPNTargets`, `UnconstrainedDelegation`, `DomainSID`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `computers.json` | `Properties`, `PrimaryGroupSID`, `AllowedToDelegate`, `AllowedToAct`, `HasSIDHistory`, `DumpSMSAPassword`, `Sessions`, `PrivilegedSessions`, `RegistrySessions`, `LocalGroups`, `UserRights`, `DCRegistryData`, `Status`, `IsDC`, `UnconstrainedDelegation`, `DomainSID`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `groups.json` | `Properties`, `Members`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `domains.json` | `GPOChanges`, `Properties`, `ChildObjects`, `Trusts`, `Links`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `gpos.json` | `Properties`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `ous.json` | `GPOChanges`, `Properties`, `Links`, `ChildObjects`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |
| `containers.json` | `Properties`, `ChildObjects`, `Aces`, `ObjectIdentifier`, `IsDeleted`, `IsACLProtected`, `ContainedBy` |

### Property-Level Keys

For each object type the validator also checks the required `Properties.*` subset -- at minimum `domain`, `name`, `distinguishedname`, `domainsid`, plus the type-specific fields in `dataset-strategy/04-sharphound-output-mapping.md`.

### Referential Integrity Checks

Same checks as in the serializer (§ Cross-File Consistency Guarantees in `05-module-serializer.md`), re-run from the disk JSON as a defence-in-depth layer.

### Optional JSON Schema Support

If `jsonschema` is installed, load bundled schemas (derived from BloodHound CE repo) and run formal validation. Missing `jsonschema` downgrades to the manual checks above (warning, not error).

---

## `validator/stats_reporter.py`

### Responsibilities

1. Count objects per type and compare against the targets in `dataset-strategy/00-overview.md` § Key Statistics.
2. Verify attack path coverage -- every path from `dataset-strategy/02` has a matching entry in `attack_paths/registry.py`.
3. Compute the misconfiguration coverage matrix -- every `M01`-`M18` from `dataset-strategy/03` is referenced by at least one injected path.
4. Compute noise-vs-signal ratio.
5. Emit a Markdown summary that can be copy-pasted into a PR description.

### Required Checks

| Check | Pass criteria |
|---|---|
| Total users | 2,500-2,900 |
| Total computers | 3,000-3,400 |
| Total groups | 300-400 |
| Total OUs | 35-45 |
| Total GPOs | 22-28 |
| Total containers | 12-18 |
| Named users present | All 25+ names from doc 00 § Key Users |
| Named computers present | All 20+ names from doc 00 § Key Computers |
| Named groups present | All 25+ names from doc 00 § Key Groups |
| Named GPOs present | All 9 names from doc 00 § Key GPOs |
| Attack paths injected | ≥ 51 |
| Path categories covered | 14 (A -- N) |
| Misconfigurations covered | 18 (M01 -- M18) |
| Choke points reachable | 6 (all from doc 05) |
| Multi-path admins | 7 users each in ≥ 3 paths |
| Tier 0 principals | DA membership matches baseline + 2 misconfigurations |
| Disabled accounts in DA / owning groups | > 0 (M08 required) |
| Unconstrained delegation on non-DC | ≥ 2 (M09 required) |
| Noise ratio | 90% -- 97% correctly-configured objects |

### Output Report Format

```
### Generation Report -- MERIDIAN.LOCAL (seed=20250316)

**Objects**
- users:      2,713 (OK)
- computers:  3,186 (OK)
- groups:       352 (OK)
- ous:           40 (OK)
- gpos:          25 (OK)
- containers:    15 (OK)

**Attack Paths**
- 51/51 paths injected
- 14/14 categories covered
- 18/18 misconfigurations covered
- 6/6 choke points reachable
- 7/7 multi-path admins confirmed

**Schema Compliance** -- PASSED
**Referential Integrity** -- PASSED

Total findings: 0 errors, 3 warnings, 5 info
```

---

## `main.py` Integration

```python
from serializer import SharpHoundWriter
from validator import run_validation

def main(args):
    store = build_store(args)
    writer = SharpHoundWriter(args.output, timestamp=args.timestamp)
    paths = writer.write_all(store)

    report = run_validation(paths, registry=attack_paths.registry, store=store)
    report.print()
    report.save(args.output / "validation_report.md")

    if not report.passed:
        sys.exit(1)
```

---

## CLI

The validator can also be run standalone against an existing output directory:

```bash
python main.py --validate-only ./output
```

This is useful for CI -- validate a dataset that was generated elsewhere.

---

## Testing

1. **Happy-path test**: run end-to-end generator -> validator returns `passed=True`.
2. **Break-and-detect tests**: delete one edge from a JSON file; validator detects exactly one failing path.
3. **Schema regression**: mutate one `Properties` key name; validator raises schema error.
4. **Coverage regression**: remove an attack path from registry; stats reporter flags missing coverage.

---

## Cross-References

- Attack path catalogue: `dataset-strategy/02-attack-paths-catalog.md`
- Misconfiguration list (M01-M18): `dataset-strategy/03-misconfigurations-by-design.md`
- Choke points and multi-path admins: `dataset-strategy/05-convergent-paths-and-choke-points.md`
- SharpHound JSON schemas: `dataset-strategy/04-sharphound-output-mapping.md`
- Generator targets: `dataset-strategy/00-overview.md` § Key Statistics
