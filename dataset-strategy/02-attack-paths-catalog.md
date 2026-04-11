# 02 - Attack Paths Catalog

This document defines all attack paths to embed in the dataset. Each path is categorized by difficulty (how commonly seen in the wild vs. how subtle it is), the BloodHound edges involved, and the narrative that makes it realistic for a financial institution.

---

## Legend

- **Difficulty**: `Common` (seen in most engagements), `Moderate` (requires some knowledge), `Advanced` (subtle, often missed by defenders)
- **Edges**: The BloodHound relationship types used in the path
- **Hops**: Number of steps from initial foothold to objective

---

## CATEGORY A: Kerberoasting Chains

### A1 - Classic Kerberoast to DA via Service Account
**Difficulty**: Common | **Hops**: 3

```
j.patel (IT Helpdesk user)
  --[MemberOf]--> GRP-Helpdesk-L1
  --[GenericAll on svc_sqlserver_reporting (has SPN, weak password)]
  
svc_sqlserver_reporting (Kerberoastable)
  --[MemberOf]--> GRP-Server-SQL-Admins
  --[AdminTo]--> SQL-COREBANK-01

SQL-COREBANK-01
  --[HasSession]--> m.chen-t1adm (Tier 1 Admin)
  --[MemberOf]--> GRP-Server-SQL-Admins
  --[MemberOf]--> Domain Admins   <-- MISCONFIGURATION: T1 admin in DA
```

**Narrative**: The SQL reporting service account was set up years ago with a password that meets minimum complexity but is easily crackable. The Tier 1 DBA admin was temporarily added to Domain Admins during an emergency migration and never removed.

---

### A2 - Kerberoast via SPN on User Account
**Difficulty**: Common | **Hops**: 2

```
Any authenticated user
  --[Kerberoast]--> svc_iis_portal (has SPN: HTTP/WEB-PORTAL-01)
  
svc_iis_portal
  --[GenericAll]--> WEB-PORTAL-01
  --[AdminTo]--> WEB-PORTAL-01
  --[HasSession]--> r.nakamura-t1adm

r.nakamura-t1adm
  --[MemberOf]--> GRP-Server-Web-Admins
  --[GenericWrite]--> GRP-IT-Users  <-- Can add members to IT groups
```

**Narrative**: IIS application pool identity uses a regular user account with an SPN instead of a gMSA. A web admin has GenericWrite on the IT users group to manage web application access.

---

## CATEGORY B: ACL Abuse Chains

### B1 - Helpdesk Password Reset to Executive Account
**Difficulty**: Common | **Hops**: 2

```
a.johnson (Helpdesk L2 staff)
  --[MemberOf]--> GRP-Helpdesk-L2
  --[ForceChangePassword]--> c.whitfield (CFO)
  
c.whitfield (CFO)
  --[MemberOf]--> GRP-Executives
  --[MemberOf]--> GRP-Finance-Admins   <-- Exec in admin group
  --[GenericAll]--> OU=Finance           <-- Full control over Finance OU
```

**Narrative**: Helpdesk L2 is granted password reset rights over all user OUs, including Executives. The CFO was added to Finance Admins to "see everything" during an audit. This is detectable by name: helpdesk resetting executive passwords makes no operational sense.

---

### B2 - WriteDACL Chain Through Nested Groups
**Difficulty**: Moderate | **Hops**: 4

```
s.okafor (Marketing Analyst)
  --[MemberOf]--> GRP-Marketing-Users
  --[MemberOf]--> GRP-SharePoint-Contributors  (nested)
  --[WriteDacl]--> GRP-SharePoint-Admins

GRP-SharePoint-Admins
  --[GenericAll]--> APP-SHAREPOINT-01
  --[AdminTo]--> APP-SHAREPOINT-01
  --[HasSession]--> d.kowalski-t1adm

d.kowalski-t1adm
  --[MemberOf]--> GRP-Server-App-Admins
  --[WriteDacl]--> GRP-Tier0-Admins
```

**Narrative**: When SharePoint was deployed, the vendor was given WriteDACL on the admin group to "configure access." The permission was set on a contributor group and never cleaned up. The T1 admin has WriteDACL on Tier 0 due to a broken delegation during AD restructuring.

---

### B3 - Owns Chain: Departing Admin Still Owns Critical Objects
**Difficulty**: Moderate | **Hops**: 3

```
tmp_migration2024 (disabled but not deleted)
  --[Owns]--> GRP-Server-SQL-Admins
  
(If re-enabled or password reset:)
tmp_migration2024
  --[Owns]--> GRP-Server-SQL-Admins
  --[WriteDacl]--> GRP-Server-SQL-Admins  (via ownership)
  --[AddMember]--> GRP-Server-SQL-Admins  (grant self)
  --[AdminTo]--> SQL-COREBANK-01, SQL-TRADING-01, ORA-TRADING-01
```

**Narrative**: A temporary admin account created for a database migration project still owns the SQL Admins group. It was disabled but never deleted, and no one changed the group ownership.

---

### B4 - WriteOwner to DA via GPO
**Difficulty**: Advanced | **Hops**: 4

```
l.fernandez (IT Security Analyst)
  --[MemberOf]--> GRP-IT-Security
  --[WriteOwner]--> GPO-SEC-AuditPolicy

(Change ownership, then WriteDACL on GPO)
GPO-SEC-AuditPolicy
  --[GPLink]--> OU=Tier 0

(Modify GPO to add scheduled task or startup script)
  --> Code execution on Domain Controllers
  --> Domain Admin
```

**Narrative**: The IT security team was given WriteOwner on audit GPOs so they could manage audit policy. However, this GPO is linked to the Tier 0 OU containing DCs, creating a path to full domain compromise.

---

## CATEGORY C: Delegation Abuse

### C1 - Unconstrained Delegation on Legacy Server
**Difficulty**: Common | **Hops**: 2

```
FS-HQ-01 (File Server, Unconstrained Delegation = true)
  --[Any admin authenticating]--> captures TGT
  
Any domain admin using file shares on FS-HQ-01
  --> TGT captured
  --> Pass-the-ticket to Domain Admin
```

**Narrative**: The legacy file server at HQ was set up in 2012 and configured with unconstrained delegation to support a legacy printing integration. No one removed it because "it still works."

---

### C2 - Constrained Delegation to CIFS on DC
**Difficulty**: Moderate | **Hops**: 2

```
svc_backup_agent
  --[AllowedToDelegate]--> CIFS/DC-HQ-01.MERIDIAN.LOCAL
  
(Obtain svc_backup_agent credentials via Kerberoast or password reuse)
  --[S4U2Proxy]--> impersonate any user to CIFS on DC-HQ-01
  --> Access DC file system as Domain Admin
```

**Narrative**: The backup service account needs to read files from the DC for backup purposes. IT configured constrained delegation to CIFS on the DC rather than using a proper backup agent.

---

### C3 - Resource-Based Constrained Delegation (RBCD) via Machine Account Quota
**Difficulty**: Advanced | **Hops**: 3

```
Any authenticated user (MachineAccountQuota = 10)
  --[Create computer object: FAKEPC$]
  
e.singh (Developer)
  --[MemberOf]--> GRP-Dev-Users
  --[GenericWrite on APP-PAYMENT-01]  (to write msDS-AllowedToActOnBehalfOfOtherIdentity)
  
FAKEPC$
  --[AllowedToAct]--> APP-PAYMENT-01
  --[S4U2Self + S4U2Proxy]--> impersonate admin on APP-PAYMENT-01
  --> Compromise payment application server
```

**Narrative**: Developers have GenericWrite on dev/staging servers for deployment automation. However, the same permission was accidentally applied to the production payment server. Combined with default MachineAccountQuota, any user can create a computer and abuse RBCD.

---

## CATEGORY D: Group Nesting Abuse

### D1 - Deeply Nested Path to Domain Admins
**Difficulty**: Moderate | **Hops**: 5 (nesting)

```
r.martinez (Operations Manager)
  --[MemberOf]--> GRP-Operations-Managers
  --[MemberOf]--> GRP-Branch-Admins        (nested)
  --[MemberOf]--> GRP-ATM-Management       (nested)
  --[MemberOf]--> GRP-Server-Operations     (nested)
  --[MemberOf]--> GRP-Server-All-Admins     (nested)
  --[MemberOf]--> Administrators            (BUILTIN)
```

**Narrative**: Over the years, group nesting grew organically. Operations managers needed ATM management access, which was nested into a server group for remote management, which eventually got nested into the local Administrators built-in group for "troubleshooting."

---

### D2 - Circular Group Nesting
**Difficulty**: Advanced | **Hops**: N/A (circular)

```
GRP-App-Support --[MemberOf]--> GRP-Database-ReadAccess
GRP-Database-ReadAccess --[MemberOf]--> GRP-IT-Operations
GRP-IT-Operations --[MemberOf]--> GRP-App-Support   <-- CIRCULAR
```

**Narrative**: Three different admins each added the "other" group as a member to simplify access requests. The circular nesting means all members of any of these three groups inherit all permissions of all three.

---

## CATEGORY E: Certificate Services (AD CS) Abuse

### E1 - ESC1: Enrollee Supplies Subject Alternative Name
**Difficulty**: Moderate | **Hops**: 2

```
Any user in GRP-IT-Users
  --[Enroll]--> "MeridianWebServer" certificate template
  (Template allows enrollee to specify SAN)
  
  --[Request cert with SAN = administrator@MERIDIAN.LOCAL]
  --[Authenticate as Domain Admin via PKINIT]
```

**Narrative**: A web server certificate template was cloned from the default and configured to allow SANs so web admins could request multi-domain certificates. The template also grants enrollment to the broad IT users group instead of limiting it to web admins.

---

### E2 - ESC4: Vulnerable Certificate Template ACL
**Difficulty**: Advanced | **Hops**: 3

```
k.tanaka (Developer)
  --[MemberOf]--> GRP-Dev-Users
  --[WriteDacl]--> "MeridianCodeSigning" certificate template
  
(Modify template to enable SAN and client auth EKU)
  --[Enroll as Domain Admin]
  --[PKINIT]--> DA
```

**Narrative**: Developers were given WriteDACL on the code signing template so they could manage enrollment permissions for their CI/CD pipeline. This allows modifying the template itself into a vulnerable ESC1 configuration.

---

## CATEGORY F: Session Harvesting and Lateral Movement

### F1 - Workstation Admin to DA via Session Hopping
**Difficulty**: Common | **Hops**: 3

```
a.brooks (Helpdesk L1)
  --[MemberOf]--> GRP-Workstation-Admins-HQ
  --[AdminTo]--> WKS-HQ-00142

WKS-HQ-00142
  --[HasSession]--> c.whitfield (CFO)
  
(Dump credentials from CFO session)
c.whitfield
  --[MemberOf]--> GRP-Executives
  --[HasSession on]--> WKS-HQ-00001 (CFO workstation)
  
WKS-HQ-00001
  --[HasSession]--> j.morrison-t0adm (IT Director's T0 admin)
  
j.morrison-t0adm
  --[MemberOf]--> Domain Admins
```

**Narrative**: The CFO uses a shared meeting-room workstation. The IT director logs in with his Tier 0 admin to fix an issue on the CFO's machine (violating tiered admin model). A helpdesk admin who can dump the meeting room workstation can chain to DA.

---

### F2 - RDP Access Chain
**Difficulty**: Common | **Hops**: 3

```
p.nguyen (IT Support)
  --[MemberOf]--> GRP-Helpdesk-L1
  --[CanRDP]--> WKS-BR1-*  (all Branch 1 workstations)

WKS-BR1-00073
  --[HasSession]--> m.cohen-t1adm (Branch IT admin)

m.cohen-t1adm
  --[CanRDP]--> APP-BRANCHCORE-01  (Branch core banking app server)
  --[AdminTo]--> APP-BRANCHCORE-01

APP-BRANCHCORE-01
  --[HasSession]--> svc_corebank_prod
  
svc_corebank_prod
  --[MemberOf]--> GRP-Server-SQL-Admins (for database connectivity)
  --[AdminTo]--> SQL-COREBANK-01
```

**Narrative**: Branch IT admins RDP to both workstations and servers (no tier separation). The core banking service account is in the SQL Admins group because it needs direct database access.

---

## CATEGORY G: DCSync and Replication Abuse

### G1 - Orphaned DCSync Rights
**Difficulty**: Moderate | **Hops**: 1

```
svc_adconnect_old
  --[GetChanges + GetChangesAll on domain]--> DCSync

(Account was for old Azure AD Connect instance, decommissioned but rights remain)
(Account is enabled, password never expires, last logon > 1 year ago)
```

**Narrative**: When the company migrated from Azure AD Connect v1 to v2, a new service account was created. The old account's replication rights were never removed. It's a one-hop path to full domain compromise if the password is cracked or found in a backup.

---

### G2 - DCSync via Group Chain
**Difficulty**: Advanced | **Hops**: 3

```
ext_accenture_rsingh (External Contractor)
  --[MemberOf]--> GRP-Vendor-IT-Support
  --[MemberOf]--> GRP-AD-Monitoring        (nested)
  --[GenericAll]--> GRP-Directory-Replication

GRP-Directory-Replication
  --[GetChanges + GetChangesAll on domain]--> DCSync
```

**Narrative**: An external vendor's support group was nested into AD Monitoring for "read-only monitoring." AD Monitoring has GenericAll on a custom group that holds DCSync rights (created for a SIEM integration). The external contractor can add themselves to the replication group.

---

## CATEGORY H: GPO Abuse

### H1 - GPO Applied to Tier 0 with Weak Permissions
**Difficulty**: Moderate | **Hops**: 2

```
GRP-IT-Operations
  --[GenericWrite]--> GPO-Tier0-SoftwareDeployment

GPO-Tier0-SoftwareDeployment
  --[GPLink]--> OU=Domain Controllers

(Modify GPO scheduled task to execute payload on DCs)
  --> Domain Admin
```

**Narrative**: IT Operations was given write access to a software deployment GPO to push patches. That GPO is linked to the DC OU, meaning modifying it gives code execution on every DC.

---

### H2 - GPO Edit Rights via Creator Ownership
**Difficulty**: Advanced | **Hops**: 2

```
b.rossi (former IT contractor, disabled account)
  --[Owns]--> GPO-APP-BranchKiosk

GPO-APP-BranchKiosk
  --[GPLink]--> OU=Kiosk Terminals (200+ kiosk machines)

(If b.rossi account is re-enabled or ownership is leveraged)
  --> Code execution on all kiosk terminals
  --> Lateral movement into branch network
```

**Narrative**: A contractor created the kiosk GPO and remained as owner. Even though the account is disabled, if password reset is possible (helpdesk can reset any user), the ownership can be exploited.

---

## CATEGORY I: Trust and SID History Abuse

### I1 - SID History Injection (if multi-domain)
**Difficulty**: Advanced | **Hops**: 1

```
migrated_admin (user from old domain migration)
  --[HasSIDHistory]--> S-1-5-21-<OLD_DOMAIN>-512 (DA of old domain)
  
(Old domain SID is still trusted in forest)
  --> Potential cross-domain privilege escalation
```

**Narrative**: During a previous acquisition/merger, users were migrated with SID History preserved. A migrated admin still carries the DA SID of the decommissioned domain.

---

## CATEGORY J: LAPS and Local Admin Abuse

### J1 - LAPS Read Access Over-Delegation
**Difficulty**: Common | **Hops**: 2

```
GRP-Helpdesk-L1
  --[ReadLAPSPassword]--> All computers in OU=Workstations (correct)
  --[ReadLAPSPassword]--> All computers in OU=Servers    <-- MISCONFIGURATION

(Helpdesk reads LAPS password for SQL-COREBANK-01)
  --[AdminTo]--> SQL-COREBANK-01
  --[HasSession]--> svc_corebank_prod
  --> Lateral movement into production database tier
```

**Narrative**: When LAPS was deployed, the ACL template was applied identically to both workstation and server OUs. Helpdesk only needs workstation LAPS access, but servers were included.

---

## CATEGORY K: Shadow Admins and Hidden Paths

### K1 - WriteAccountRestrictions Leading to RBCD
**Difficulty**: Advanced | **Hops**: 2

```
GRP-HR-IT-Liaison
  --[WriteAccountRestrictions]--> HR application servers

(WriteAccountRestrictions includes msDS-AllowedToActOnBehalfOfOtherIdentity)
  --> Configure RBCD on HR servers
  --> Impersonate admin on HR servers
  --> Access sensitive employee data, PII
```

**Narrative**: HR IT liaisons were delegated the ability to manage "logon restrictions" on HR servers. This delegation also includes RBCD attributes, creating a hidden admin path.

---

### K2 - AddKeyCredentialLink (Shadow Credentials)
**Difficulty**: Advanced | **Hops**: 2

```
GRP-PKI-Operators
  --[AddKeyCredentialLink]--> Domain Controllers

(Add shadow credential to DC machine account)
  --[Request TGT as DC via PKINIT]
  --[DCSync]--> Full domain compromise
```

**Narrative**: PKI Operators were delegated the ability to manage key credentials on computer objects for certificate enrollment troubleshooting. This delegation extends to DC computer objects.

---

## Attack Path Summary Matrix

| ID | Name | Difficulty | Hops | Key Edge | Target |
|---|---|---|---|---|---|
| A1 | Kerberoast SVC to DA | Common | 3 | AdminTo, HasSession, MemberOf | Domain Admin |
| A2 | Kerberoast IIS SPN | Common | 2 | GenericAll, HasSession | Server Admin |
| B1 | Helpdesk Reset Executive | Common | 2 | ForceChangePassword | Executive Acct |
| B2 | WriteDACL Nested Groups | Moderate | 4 | WriteDacl, GenericAll | Tier 0 |
| B3 | Orphaned Object Owner | Moderate | 3 | Owns, WriteDacl | SQL Servers |
| B4 | WriteOwner GPO to DC | Advanced | 4 | WriteOwner, GPLink | Domain Admin |
| C1 | Unconstrained Delegation | Common | 2 | TGT Capture | Domain Admin |
| C2 | Constrained Deleg to DC | Moderate | 2 | AllowedToDelegate | DC CIFS |
| C3 | RBCD via MAQ | Advanced | 3 | GenericWrite, AllowedToAct | Prod Server |
| D1 | Deep Group Nesting | Moderate | 5 | MemberOf (nested) | Builtin Admin |
| D2 | Circular Nesting | Advanced | N/A | MemberOf (circular) | Privilege Merge |
| E1 | ESC1 Cert Template | Moderate | 2 | Enroll | Domain Admin |
| E2 | ESC4 Template ACL | Advanced | 3 | WriteDacl on Template | Domain Admin |
| F1 | Session Hop Chain | Common | 3 | HasSession, AdminTo | Domain Admin |
| F2 | RDP Lateral Movement | Common | 3 | CanRDP, HasSession | SQL Servers |
| G1 | Orphaned DCSync Rights | Moderate | 1 | GetChanges | Domain |
| G2 | DCSync via Group Chain | Advanced | 3 | GenericAll, GetChanges | Domain |
| H1 | GPO Write to DC OU | Moderate | 2 | GenericWrite, GPLink | Domain Admin |
| H2 | GPO Creator Ownership | Advanced | 2 | Owns, GPLink | Kiosks/Branch |
| I1 | SID History Legacy | Advanced | 1 | HasSIDHistory | Cross-Domain DA |
| J1 | LAPS Over-Delegation | Common | 2 | ReadLAPSPassword | Servers |
| K1 | WriteAccountRestrictions | Advanced | 2 | WriteAccountRestrictions | RBCD |
| K2 | Shadow Credentials DC | Advanced | 2 | AddKeyCredentialLink | Domain Admin |
