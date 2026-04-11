# 04 - SharpHound Output Format and Data Generation Plan

This document maps the dataset strategy to the actual SharpHound v2 JSON output format used by BloodHound Community Edition, and describes the plan for generating each file.

---

## SharpHound Output Files

The dataset must produce **7 JSON files** matching SharpHound collection output:

| File | Content | Approx. Objects |
|---|---|---|
| `YYYYMMDDHHMMSS_users.json` | User accounts and their ACEs | ~2,700 |
| `YYYYMMDDHHMMSS_computers.json` | Computer objects, sessions, local groups | ~3,200 |
| `YYYYMMDDHHMMSS_groups.json` | Group memberships and ACEs | ~350 |
| `YYYYMMDDHHMMSS_domains.json` | Domain properties, trusts, GPO links | 1 |
| `YYYYMMDDHHMMSS_gpos.json` | Group Policy Objects and ACEs | ~25 |
| `YYYYMMDDHHMMSS_ous.json` | Organizational Units, links, child objects | ~40 |
| `YYYYMMDDHHMMSS_containers.json` | CN containers and child objects | ~15 |

---

## File Schema Reference

### users.json

Each user object in the `data` array:

```json
{
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "J.MORRISON@MERIDIAN.LOCAL",
    "distinguishedname": "CN=J.MORRISON,OU=IT Department,OU=Corporate Users,DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "samaccountname": "j.morrison",
    "doesanyacegrantownerrights": false,
    "doesanyinheritedacegrantownerrights": false,
    "isaclprotected": false,
    "description": "IT Director - Infrastructure",
    "whencreated": "<unix_timestamp>",
    "sensitive": false,
    "dontreqpreauth": false,
    "passwordnotreqd": false,
    "unconstraineddelegation": false,
    "pwdneverexpires": false,
    "enabled": true,
    "trustedtoauth": false,
    "smartcardrequired": false,
    "encryptedtextpwdallowed": false,
    "usedeskeyonly": false,
    "logonscriptenabled": false,
    "lockedout": false,
    "passwordcantchange": false,
    "passwordexpired": false,
    "lastlogon": "<unix_timestamp>",
    "lastlogontimestamp": "<unix_timestamp>",
    "pwdlastset": "<unix_timestamp>",
    "serviceprincipalnames": [],
    "hasspn": false,
    "displayname": "James Morrison",
    "email": "james.morrison@meridianbank.com",
    "title": "IT Director",
    "homedirectory": null,
    "userpassword": null,
    "unixpassword": null,
    "unicodepassword": null,
    "sfupassword": null,
    "logonscript": null,
    "useraccountcontrol": 512,
    "profilepath": null,
    "admincount": false,
    "supportedencryptiontypes": null,
    "sidhistory": []
  },
  "AllowedToDelegate": [],
  "PrimaryGroupSID": "S-1-5-21-3218743100-2847519641-1740010845-513",
  "HasSIDHistory": [],
  "SPNTargets": [],
  "UnconstrainedDelegation": false,
  "DomainSID": "S-1-5-21-3218743100-2847519641-1740010845",
  "Aces": [
    {
      "PrincipalSID": "S-1-5-21-...-512",
      "PrincipalType": "Group",
      "RightName": "Owns",
      "IsInherited": false,
      "InheritanceHash": ""
    }
  ],
  "ObjectIdentifier": "S-1-5-21-3218743100-2847519641-1740010845-<RID>",
  "IsDeleted": false,
  "IsACLProtected": false,
  "ContainedBy": {
    "ObjectIdentifier": "<OU-GUID>",
    "ObjectType": "OU"
  }
}
```

**Key fields for attack paths:**
- `Aces[]`: ACL entries - where ForceChangePassword, GenericAll, WriteDacl, WriteOwner, GenericWrite, AllExtendedRights, AddMember, etc. are defined
- `serviceprincipalnames` / `hasspn`: Kerberoastable if SPN is set
- `dontreqpreauth`: AS-REP Roastable if true
- `unconstraineddelegation`: Delegation abuse
- `trustedtoauth`: Constrained delegation
- `AllowedToDelegate[]`: Constrained delegation targets
- `HasSIDHistory[]`: SID history injection
- `admincount`: AdminSDHolder protection flag
- `enabled`: Account status
- `pwdneverexpires` / `passwordnotreqd`: Password policy violations
- `lastlogon` / `pwdlastset`: Stale account detection

### computers.json

Each computer object in the `data` array:

```json
{
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "SQL-COREBANK-01.MERIDIAN.LOCAL",
    "distinguishedname": "CN=SQL-COREBANK-01,OU=Database Servers,OU=Servers,OU=Tier 1,DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "samaccountname": "SQL-COREBANK-01$",
    "haslaps": false,
    "isaclprotected": false,
    "description": "Core Banking SQL Server - Production",
    "whencreated": "<unix_timestamp>",
    "enabled": true,
    "unconstraineddelegation": false,
    "trustedtoauth": false,
    "isdc": false,
    "lastlogon": "<unix_timestamp>",
    "lastlogontimestamp": "<unix_timestamp>",
    "pwdlastset": "<unix_timestamp>",
    "serviceprincipalnames": ["MSSQLSvc/SQL-COREBANK-01.MERIDIAN.LOCAL:1433"],
    "operatingsystem": "Windows Server 2019 Standard",
    "sidhistory": []
  },
  "PrimaryGroupSID": "S-1-5-21-...-515",
  "AllowedToDelegate": [],
  "AllowedToAct": [],
  "HasSIDHistory": [],
  "DumpSMSAPassword": [],
  "Sessions": {
    "Results": [
      {"UserSID": "S-1-5-21-...-<RID>", "ComputerSID": "S-1-5-21-...-<RID>"}
    ],
    "Collected": true,
    "FailureReason": null
  },
  "PrivilegedSessions": {
    "Results": [],
    "Collected": true,
    "FailureReason": null
  },
  "RegistrySessions": {
    "Results": [],
    "Collected": true,
    "FailureReason": null
  },
  "LocalGroups": [
    {
      "Results": [
        {"ObjectIdentifier": "S-1-5-21-...-<RID>", "ObjectType": "Group"}
      ],
      "Collected": true,
      "FailureReason": null,
      "Name": "Administrators"
    },
    {
      "Results": [],
      "Collected": true,
      "FailureReason": null,
      "Name": "Remote Desktop Users"
    }
  ],
  "UserRights": [],
  "DCRegistryData": {"CertificateMappingMethods": null, "StrongCertificateBindingEnforcement": null},
  "Status": {"Connectable": true, "Error": null},
  "IsDC": false,
  "UnconstrainedDelegation": false,
  "DomainSID": "S-1-5-21-3218743100-2847519641-1740010845",
  "Aces": [],
  "ObjectIdentifier": "S-1-5-21-...-<RID>",
  "IsDeleted": false,
  "IsACLProtected": false,
  "ContainedBy": {
    "ObjectIdentifier": "<OU-GUID>",
    "ObjectType": "OU"
  }
}
```

**Key fields for attack paths:**
- `Sessions.Results[]`: Active sessions (HasSession edges)
- `LocalGroups[]`: Who is local admin (AdminTo edges), RDP (CanRDP), DCOM (ExecuteDCOM), PSRemote (CanPSRemote)
- `AllowedToDelegate[]`: Constrained delegation targets
- `AllowedToAct[]`: Resource-based constrained delegation
- `unconstraineddelegation`: TGT capture
- `haslaps`: LAPS deployment
- `isdc`: Domain Controller
- `operatingsystem`: Legacy OS identification

### groups.json

```json
{
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "GRP-SERVER-SQL-ADMINS@MERIDIAN.LOCAL",
    "distinguishedname": "CN=GRP-Server-SQL-Admins,OU=Security Groups,OU=Groups,DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "samaccountname": "GRP-Server-SQL-Admins",
    "isaclprotected": false,
    "description": "SQL Server administrators - all database servers",
    "whencreated": "<unix_timestamp>",
    "admincount": false
  },
  "Members": [
    {"ObjectIdentifier": "S-1-5-21-...-<RID>", "ObjectType": "User"},
    {"ObjectIdentifier": "S-1-5-21-...-<RID>", "ObjectType": "User"},
    {"ObjectIdentifier": "S-1-5-21-...-<RID>", "ObjectType": "Group"}
  ],
  "Aces": [],
  "ObjectIdentifier": "S-1-5-21-...-<RID>",
  "IsDeleted": false,
  "IsACLProtected": false,
  "ContainedBy": {
    "ObjectIdentifier": "<OU-GUID>",
    "ObjectType": "OU"
  }
}
```

**Key fields for attack paths:**
- `Members[]`: Group membership (MemberOf edges)
- `Aces[]`: ACLs on the group (who can modify it)

### domains.json

```json
{
  "GPOChanges": {
    "LocalAdmins": [], "RemoteDesktopUsers": [],
    "DcomUsers": [], "PSRemoteUsers": [],
    "AffectedComputers": []
  },
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "MERIDIAN.LOCAL",
    "distinguishedname": "DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "functionallevel": "2016",
    "machineaccountquota": 10,
    "minpwdlength": 8,
    "pwdhistorylength": 24,
    "lockoutthreshold": 5,
    "minpwdage": "1 day",
    "maxpwdage": "90 days",
    "lockoutduration": "30 minutes",
    "expirepasswordsonsmartcardonlyaccounts": false
  },
  "ChildObjects": [],
  "Trusts": [],
  "Links": [{"IsEnforced": false, "GUID": "<GPO-GUID>"}],
  "Aces": [],
  "ObjectIdentifier": "S-1-5-21-3218743100-2847519641-1740010845"
}
```

### gpos.json

```json
{
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "GPO-SEC-AUDITPOLICY@MERIDIAN.LOCAL",
    "distinguishedname": "CN={<GUID>},CN=POLICIES,CN=SYSTEM,DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "isaclprotected": false,
    "whencreated": "<unix_timestamp>",
    "gpcpath": "\\\\MERIDIAN.LOCAL\\SYSVOL\\MERIDIAN.LOCAL\\POLICIES\\{<GUID>}"
  },
  "Aces": [],
  "ObjectIdentifier": "<GPO-GUID>",
  "IsDeleted": false,
  "IsACLProtected": false,
  "ContainedBy": null
}
```

### ous.json

```json
{
  "GPOChanges": {
    "LocalAdmins": [], "RemoteDesktopUsers": [],
    "DcomUsers": [], "PSRemoteUsers": [],
    "AffectedComputers": []
  },
  "Properties": {
    "domain": "MERIDIAN.LOCAL",
    "name": "DATABASE SERVERS@MERIDIAN.LOCAL",
    "distinguishedname": "OU=Database Servers,OU=Servers,OU=Tier 1,DC=MERIDIAN,DC=LOCAL",
    "domainsid": "S-1-5-21-3218743100-2847519641-1740010845",
    "description": "Production database servers",
    "whencreated": "<unix_timestamp>",
    "blocksinheritance": false
  },
  "Links": [],
  "ChildObjects": [
    {"ObjectIdentifier": "S-1-5-21-...-<RID>", "ObjectType": "Computer"}
  ],
  "Aces": [],
  "ObjectIdentifier": "<OU-GUID>",
  "IsDeleted": false,
  "IsACLProtected": false,
  "ContainedBy": {
    "ObjectIdentifier": "<PARENT-OU-GUID>",
    "ObjectType": "OU"
  }
}
```

---

## Data Generation Strategy

### Phase 1: Skeleton Infrastructure

Build the static structure first:

1. **Domain object** with realistic properties (password policy, MachineAccountQuota=10)
2. **OU tree** following the structure in doc 01, each OU with a GUID
3. **GPO objects** (25 GPOs) linked to appropriate OUs
4. **Container objects** (Users, Computers, System, etc.)

### Phase 2: Population (Bulk Objects)

Generate bulk objects for realism. Most objects are "noise" -- correctly configured:

| Object Type | Quantity | Method |
|---|---|---|
| Regular users | ~2,200 | Realistic first/last names, distributed across departments |
| Admin accounts | ~50 | Matching `*-adm`, `*-t1adm`, `*-t0adm` patterns |
| Service accounts | ~120 | `svc_*` pattern, various applications |
| External accounts | ~80 | `ext_<vendor>_<name>` pattern |
| Temporary accounts | ~10 | `tmp_*` pattern, some disabled |
| Disabled accounts | ~200 | Moved to `OU=Disabled Accounts` |
| Workstations | ~2,800 | `WKS-<SITE>-NNNNN` pattern |
| Servers | ~400 | Named by role (SQL-, ORA-, APP-, WEB-, FS-, etc.) |
| Domain Controllers | 4 | `DC-<SITE>-NN` |
| Security Groups | ~200 | `GRP-*` pattern |
| Distribution Groups | ~50 | `DL-*` pattern |
| Role Groups | ~40 | `ROL-*` pattern |
| Application Groups | ~60 | `PAG-*` pattern |

### Phase 3: Legitimate Relationships (Baseline)

Build the "correct" baseline that a well-configured AD would have:

- **Group memberships**: Users in their department groups, admin accounts in tier-appropriate admin groups
- **ACLs on OUs**: Domain Admins own Tier 0, Tier 1 admins manage servers, Tier 2 admins manage workstations
- **Sessions**: Admins logged into their tier-appropriate machines
- **LocalGroups**: Correct local admin assignments on servers and workstations
- **GPO links**: Appropriate GPOs linked to correct OUs

### Phase 4: Inject Misconfigurations

Layer the misconfigurations from doc 03 on top of the baseline:

1. **ACE injection**: Add the misconfigured ACEs (ForceChangePassword, GenericAll, WriteDacl, etc.)
2. **Group nesting**: Create the nested and circular group paths from doc 02
3. **Session placement**: Place strategic admin sessions on compromised-path machines
4. **Delegation flags**: Set unconstrained/constrained delegation on target computers
5. **Stale accounts**: Configure disabled accounts with residual permissions
6. **Service account misconfig**: SPNs, PasswordNeverExpires, wrong group memberships

### Phase 5: Validation

After generation, validate:

1. **Every attack path from doc 02 is traversable** using the generated data
2. **Every misconfiguration from doc 03 is present** in the ACEs/properties
3. **The "noise" data is realistic** -- correct tiering, sensible group names, realistic session distribution
4. **No accidental attack paths** exist outside the designed ones (or document any emergent ones)
5. **BloodHound CE can ingest the data** without errors

---

## SID Assignment Plan

To keep SIDs consistent across all files:

```
Domain SID:     S-1-5-21-3218743100-2847519641-1740010845

Built-in RIDs:
  500  = Administrator (default)
  501  = Guest
  502  = KRBTGT
  512  = Domain Admins
  513  = Domain Users
  514  = Domain Guests
  515  = Domain Computers
  516  = Domain Controllers
  518  = Schema Admins
  519  = Enterprise Admins
  521  = Read-only Domain Controllers
  525  = Protected Users
  526  = Key Admins
  527  = Enterprise Key Admins

Custom RID ranges:
  1000-1099   = Tier 0 admin accounts
  1100-1199   = Tier 1 admin accounts
  1200-1299   = Tier 2 admin accounts
  1300-1499   = Service accounts
  1500-1599   = External / contractor accounts
  1600-1699   = Temporary accounts
  1700-1999   = Reserved
  2000-4999   = Regular user accounts
  5000-5499   = Security groups (custom)
  5500-5699   = Distribution groups
  5700-5899   = Role groups
  5900-5999   = Application groups
  6000-8999   = Computer accounts (servers)
  9000-19999  = Computer accounts (workstations)
```

---

## Implementation Approach

The dataset generator should be a **Python script** that:

1. Reads configuration from YAML/JSON defining the company structure
2. Uses name generation libraries (e.g., `faker`) for realistic names
3. Builds an internal graph of all objects and relationships
4. Injects attack paths as configured overlays
5. Serializes to SharpHound v2 JSON format
6. Outputs the 7 JSON files with a consistent timestamp prefix

This approach allows:
- **Reproducibility**: Same config = same dataset (with seed)
- **Parameterization**: Adjust company size, number of attack paths, difficulty mix
- **Extensibility**: Add new attack path templates without rewriting the generator
- **Validation**: Graph queries can verify all paths are traversable before export
