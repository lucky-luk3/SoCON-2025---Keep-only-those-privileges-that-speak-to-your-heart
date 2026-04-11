# 02 - Attack Paths Catalog

This document defines all attack paths to embed in the dataset. Each path is categorized by difficulty (how commonly seen in the wild vs. how subtle it is), the BloodHound edges involved, and the narrative that makes it realistic for a financial institution.

---

## Legend

- **Difficulty**: `Common` (seen in most engagements), `Moderate` (requires some knowledge), `Advanced` (subtle, often missed by defenders)
- **Edges**: The BloodHound relationship types used in the path
- **Hops**: Number of steps from initial foothold to objective

---

## CATEGORY A: Kerberoasting Chains

### Kerberoast-SQL-to-DA: Classic Kerberoast to DA via Service Account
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

### Kerberoast-IIS-to-WebServer: Kerberoast via SPN on User Account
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

### Helpdesk-Resets-CFO-Password: Helpdesk Password Reset to Executive Account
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

### SharePoint-WriteDACL-to-Tier0: WriteDACL Chain Through Nested Groups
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

### Stale-TmpAccount-Owns-SQLAdmins: Departing Admin Still Owns Critical Objects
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

### SecurityTeam-WriteOwner-AuditGPO-to-DA: WriteOwner to DA via GPO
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

### FileServer-Unconstrained-Delegation: Unconstrained Delegation on Legacy Server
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

### Backup-Constrained-Delegation-to-DC: Constrained Delegation to CIFS on DC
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

### Developer-RBCD-PaymentServer: Resource-Based Constrained Delegation (RBCD) via Machine Account Quota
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

### Operations-Deep-Nesting-to-BuiltinAdmin: Deeply Nested Path to Domain Admins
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

### AppSupport-DBAccess-ITOps-Circular-Nesting: Circular Group Nesting
**Difficulty**: Advanced | **Hops**: N/A (circular)

```
GRP-App-Support --[MemberOf]--> GRP-Database-ReadAccess
GRP-Database-ReadAccess --[MemberOf]--> GRP-IT-Operations
GRP-IT-Operations --[MemberOf]--> GRP-App-Support   <-- CIRCULAR
```

**Narrative**: Three different admins each added the "other" group as a member to simplify access requests. The circular nesting means all members of any of these three groups inherit all permissions of all three.

---

## CATEGORY E: Certificate Services (AD CS) Abuse

### CertTemplate-ESC1-SAN-Abuse: Enrollee Supplies Subject Alternative Name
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

### CertTemplate-ESC4-WriteDACL: Vulnerable Certificate Template ACL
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

### Workstation-Session-Hop-to-DA: Workstation Admin to DA via Session Hopping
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

### RDP-Branch-Lateral-to-SQL: RDP Access Chain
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

### Stale-ADConnect-DCSync: Orphaned DCSync Rights
**Difficulty**: Moderate | **Hops**: 1

```
svc_adconnect_old
  --[GetChanges + GetChangesAll on domain]--> DCSync

(Account was for old Azure AD Connect instance, decommissioned but rights remain)
(Account is enabled, password never expires, last logon > 1 year ago)
```

**Narrative**: When the company migrated from Azure AD Connect v1 to v2, a new service account was created. The old account's replication rights were never removed. It's a one-hop path to full domain compromise if the password is cracked or found in a backup.

---

### Contractor-Group-Chain-to-DCSync: DCSync via Group Chain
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

### ITOps-GPO-Write-to-DC-OU: GPO Applied to Tier 0 with Weak Permissions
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

### Contractor-Owns-Kiosk-GPO: GPO Edit Rights via Creator Ownership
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

### SIDHistory-CrossDomain-Escalation: SID History Injection (if multi-domain)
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

### Helpdesk-LAPS-Read-on-Servers: LAPS Read Access Over-Delegation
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

### HR-Liaison-RBCD-on-HRServers: WriteAccountRestrictions Leading to RBCD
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

### PKI-Shadow-Credentials-on-DC: AddKeyCredentialLink (Shadow Credentials)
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

## CATEGORY L: Object Control Without Domain Admin

These paths represent realistic misconfigurations where users or groups control other AD objects -- users, groups, computers, OUs -- without necessarily leading to Domain Admin. In a real environment, these are the most numerous type of finding.

### HR-Manager-Controls-IT-Users: HR Manager Controls IT User Accounts
**Difficulty**: Common | **Hops**: 1

```
n.williams (HR Manager)
  --[MemberOf]--> GRP-HR-Managers
  --[GenericAll]--> Users in OU=IT Department
```

**Narrative**: HR was delegated full control over the IT Department OU so they could manage employee lifecycle (onboarding/offboarding). This means any HR manager can reset passwords, modify group memberships, and set SPNs on IT staff accounts -- including admin accounts stored in the wrong OU.

---

### Finance-GenericWrite-PayrollServer: Finance Analyst Controls Payroll Server
**Difficulty**: Common | **Hops**: 2

```
v.hernandez (Finance Analyst)
  --[MemberOf]--> GRP-Finance-Users
  --[MemberOf]--> GRP-Payroll-Access     (nested)
  --[GenericWrite]--> APP-PAYROLL-01

(GenericWrite enables setting RBCD, modifying attributes)
  --> Potential full control of payroll application server
```

**Narrative**: The Payroll-Access group was granted GenericWrite so the finance team could "manage access" to the payroll application. GenericWrite on a computer enables writing the RBCD attribute.

---

### Developer-Owns-PromotedProdServer: Developer Owns Test Servers and Forgotten Prod Server
**Difficulty**: Common | **Hops**: 1

```
h.yamamoto (Senior Developer)
  --[Owns]--> DVLP-COREBANK-01 (dev server, intended)
  --[Owns]--> DVLP-COREBANK-02 (test server, intended)
  --[Owns]--> APP-STAGING-01   (staging, was "temporary")
  --[GenericAll]--> APP-PAYMENT-01  <-- MISCONFIGURATION: prod server

(Developer created the staging server which later became production)
```

**Narrative**: During a project, a developer set up a staging server that was later promoted to production. The developer retained ownership and was also granted GenericAll on the production payment server "because they know the application."

---

### BranchManager-Resets-ATM-ServiceAccount: Branch Manager Resets All Branch User Passwords
**Difficulty**: Common | **Hops**: 1

```
g.thompson (Branch Manager, BR1)
  --[MemberOf]--> GRP-Branch-Managers-BR1
  --[ForceChangePassword]--> All users in OU=BR1 Users (~300 users)
  --[ForceChangePassword]--> svc_branch_atm (ATM service account in same OU)
```

**Narrative**: Branch managers were delegated password reset to handle locked-out tellers. The delegation covers all users in the branch OU, including the ATM service account that was placed there instead of in the service accounts OU.

---

### Helpdesk-AdminTo-All-Workstations: Helpdesk L1 Controls All Workstations
**Difficulty**: Common | **Hops**: 1

```
GRP-Helpdesk-L1 (15 members)
  --[AdminTo]--> All computers in OU=HQ Workstations (~1,200 machines)
  --[AdminTo]--> All computers in OU=Branch Workstations (~1,400 machines)
  --[ReadLAPSPassword]--> All above workstations
  --[GenericAll]--> All computers in OU=Kiosk Terminals (~200 machines)
```

**Narrative**: Standard helpdesk delegation, but the sheer scope of control (2,800 machines) means any compromised L1 helpdesk account is a catastrophic lateral movement opportunity.

---

### DBA-Groups-Reset-BusinessUser-Passwords: DBA Group Controls All Database Servers and Their Service Accounts
**Difficulty**: Moderate | **Hops**: 1

```
GRP-Oracle-Admins (5 members)
  --[AdminTo]--> ORA-TRADING-01, ORA-RISK-01, ORA-WAREHOUSE-01
  --[GenericAll]--> svc_oracle_backup, svc_oracle_finance, svc_oracle_trading
  --[ForceChangePassword]--> Users in OU=Finance (M01 misconfiguration)

GRP-Server-SQL-Admins (8 members)
  --[AdminTo]--> SQL-COREBANK-01, SQL-TRADING-01, SQL-REPORTING-01, SQL-RISK-01
  --[GenericAll]--> svc_sqlserver_reporting, svc_sql_corebank, svc_sql_risk
  --[ForceChangePassword]--> Users in OU=Human Resources (M01 misconfiguration)
```

**Narrative**: DBA groups legitimately control their database servers and service accounts. But the added ForceChangePassword over business user OUs (M01) expands their blast radius into business users -- which is detectable by name analysis.

---

### AppManager-Controls-AllAppServers: Application Owner Controls Multiple Unrelated Servers
**Difficulty**: Moderate | **Hops**: 2

```
t.garcia (Application Manager)
  --[MemberOf]--> GRP-App-Owners
  --[GenericAll]--> APP-PAYMENT-01
  --[GenericAll]--> APP-SHAREPOINT-01
  --[GenericAll]--> WEB-PORTAL-01
  --[GenericAll]--> WEB-MARKETING-01
  --[WriteDacl]--> GRP-App-Support

(App Manager can modify App-Support group ACLs, granting themselves or others any right)
```

**Narrative**: Over time, the application manager role accumulated GenericAll over every application server as new apps were deployed. This person controls the entire Tier 1 application layer. The WriteDACL on App-Support is from when they set up the support team's access.

---

### Splunk-Contractor-to-Monitoring-Infra: Contractor Controls Monitoring Infrastructure
**Difficulty**: Moderate | **Hops**: 2

```
ext_splunk_jdoe (Splunk vendor contractor)
  --[MemberOf]--> GRP-Vendor-Monitoring
  --[AdminTo]--> MGMT-SIEM-01
  --[AdminTo]--> MGMT-SYSLOG-01
  --[GenericWrite]--> MGMT-SCCM-01

MGMT-SIEM-01
  --[HasSession]--> svc_monitoring_prod (which is in GRP-Helpdesk-L2, M05)
```

**Narrative**: The Splunk vendor has admin access to monitoring servers, which is expected. But the monitoring service account on that server has helpdesk L2 permissions, creating a hidden chain from an external contractor to password reset capability.

---

### SCCM-PushAccount-GenericAll-Servers: Service Account Cross-Control
**Difficulty**: Moderate | **Hops**: 1

```
svc_sccm_push
  --[GenericAll]--> All computers in OU=Workstations (~2,600 machines)
  --[GenericAll]--> All computers in OU=Servers    <-- MISCONFIGURATION

svc_monitoring_prod
  --[MemberOf]--> GRP-Helpdesk-L2
  --[ForceChangePassword]--> Users in OU=Corporate Users (via Helpdesk delegation)

svc_backup_agent
  --[MemberOf]--> GRP-VPN-FullAccess
  --[AllowedToDelegate]--> CIFS/DC-HQ-01.MERIDIAN.LOCAL
  --[GenericAll]--> FS-HQ-01, FS-BR1-01, BKP-HQ-01, BKP-DR-01
```

**Narrative**: Service accounts accumulate broad control over infrastructure. The SCCM push account has GenericAll on all machines (intended for workstations, accidentally applied to servers too). Each service account is a high-value target because of its lateral reach.

---

### ITDirector-Owns-Contractors-and-SVCs: User Owns Other Users (Forgotten Creator Rights)
**Difficulty**: Advanced | **Hops**: 1

```
j.morrison (IT Director)
  --[Owns]--> ext_accenture_rsingh
  --[Owns]--> ext_accenture_plee
  --[Owns]--> ext_cognizant_agarwal
  --[Owns]--> tmp_migration2024
  --[Owns]--> svc_adconnect_old

(IT Director created these accounts manually; ownership was never transferred)
```

**Narrative**: The IT Director personally created multiple contractor and service accounts over the years. As creator, they are the default owner. This gives implicit WriteDACL over all of these objects, including the stale DCSync-capable svc_adconnect_old.

---

### ITOps-Controls-Support-and-Backup-Groups: Group Controls Other Groups (ACL Inheritance)
**Difficulty**: Advanced | **Hops**: 2

```
GRP-IT-Operations
  --[GenericWrite]--> GRP-App-Support
  --[GenericWrite]--> GRP-Database-ReadAccess
  --[GenericAll]--> GRP-Backup-Operators

GRP-Backup-Operators
  --[AdminTo]--> BKP-HQ-01, BKP-DR-01
  --[GenericAll]--> svc_backup_agent
```

**Narrative**: IT Operations was granted write access to support and backup groups to manage team rotations. Through GRP-Backup-Operators, they effectively control the backup infrastructure, including the service account with constrained delegation to the DC.

---

## CATEGORY M: GPO Attack Paths (Expanded)

### Developers-WriteDACL-SoftwareDeployGPO: Developer Group WriteDACL on Software Deployment GPO
**Difficulty**: Moderate | **Hops**: 2

```
GRP-Dev-Users (~40 members)
  --[WriteDacl]--> GPO-APP-SoftwareDeploy

GPO-APP-SoftwareDeploy
  --[GPLink]--> OU=Developer Workstations (~200 machines)
  --[GPLink]--> OU=HQ Workstations (~1,200 machines)
```

**Narrative**: Developers were given WriteDACL on the software deployment GPO to manage package deployment in their pipeline. But the GPO is linked to both dev AND HQ workstations -- modifying it gives code execution on 1,400 machines.

---

### FinanceAdmins-Write-FinanceSoftwareGPO: Finance Group GenericWrite on Finance GPO
**Difficulty**: Moderate | **Hops**: 2

```
GRP-Finance-Admins (3 members, including CFO c.whitfield)
  --[GenericWrite]--> GPO-APP-FinanceSoftware

GPO-APP-FinanceSoftware
  --[GPLink]--> OU=Finance (~400 user machines)
```

**Narrative**: Finance admins manage their own software deployment GPO for Bloomberg terminals and accounting tools. GenericWrite means they can add startup scripts that execute on all 400 Finance department machines.

---

### NetworkVendor-Writes-VPNConfigGPO: Vendor Group Write Access on VPN GPO
**Difficulty**: Advanced | **Hops**: 3

```
ext_paloalto_mwilson (Palo Alto vendor)
  --[MemberOf]--> GRP-Vendor-Network
  --[GenericWrite]--> GPO-SEC-VPNConfig

GPO-SEC-VPNConfig
  --[GPLink]--> OU=HQ Workstations
  --[GPLink]--> OU=Branch Workstations
```

**Narrative**: The network vendor was granted write access to the VPN configuration GPO to push client updates. This GPO applies to all workstations across the company. An external vendor can modify the GPO to execute arbitrary code on ~2,600 machines.

---

### Helpdesk-WriteOwner-PasswordPolicyGPO: Helpdesk Owns Password Policy GPO
**Difficulty**: Moderate | **Hops**: 2

```
GRP-Helpdesk-L2
  --[WriteOwner]--> GPO-SEC-PasswordPolicy

GPO-SEC-PasswordPolicy
  --[GPLink]--> DC=MERIDIAN,DC=LOCAL (domain root)

(Change ownership → WriteDACL → modify GPO)
  --> Weaken domain password policy
  --> Or add logon script at domain level (all machines)
```

**Narrative**: Helpdesk L2 was granted WriteOwner on the password policy GPO so they could "adjust lockout settings during incidents." The GPO is linked to the domain root, affecting every object in the domain.

---

### SCCM-Admins-FullControl-HardeningGPO: SCCM Admin Writes to Workstation Security GPO
**Difficulty**: Common | **Hops**: 2

```
GRP-SCCM-Admins (4 members)
  --[GenericAll]--> GPO-SEC-WorkstationHardening

GPO-SEC-WorkstationHardening
  --[GPLink]--> OU=HQ Workstations
  --[GPLink]--> OU=Branch Workstations
  --[GPLink]--> OU=Kiosk Terminals
```

**Narrative**: SCCM admins have full control over the workstation hardening GPO to manage security baselines. This covers all workstations and kiosks (~2,800 machines). Modifying this GPO gives code execution across the entire Tier 2.

---

### OrphanedDA-GenericWrite-DCLogonBannerGPO: Orphaned Write Rights on DC Logon Banner GPO
**Difficulty**: Advanced | **Hops**: 3

```
m.petrov (regular user, adminCount orphan from M12)
  --[GenericWrite]--> GPO-SEC-DCLogonBanner

GPO-SEC-DCLogonBanner
  --[GPLink]--> OU=Domain Controllers

(m.petrov was granted GenericWrite when they were a DA; AdminSDHolder 
cleaned the user's ACLs but NOT the ACLs on the GPO)
```

**Narrative**: m.petrov was formerly a Domain Admin. When removed, AdminSDHolder cleaned inherited permissions on the user object but the explicit ACE they had on the DC logon banner GPO was never cleaned up. A regular user has write access to a GPO that applies to all DCs.

---

## CATEGORY N: Convergent Paths (New Entries for Choke Points)

These paths are new connections that create convergent attack paths through shared choke points. See `05-convergent-paths-and-choke-points.md` for the full convergence diagrams.

### Oracle-Admins-Control-DBA-Admin: DBA Group Has GenericAll Over Fellow DBA Admin
**Difficulty**: Moderate | **Hops**: 2

```
GRP-Oracle-Admins (5 members)
  --[GenericAll]--> m.chen-t1adm

m.chen-t1adm
  --[MemberOf]--> Domain Admins
  --> Domain Admin
```

**Narrative**: The Oracle DBA group was given GenericAll over the SQL DBA admin's Tier 1 account so they could manage cross-team admin accounts during on-call rotations. Since m.chen-t1adm is in Domain Admins, this creates a direct path from any Oracle DBA to DA.

**Choke point**: m.chen-t1adm (4 paths converge here)

---

### IT-Security-WriteDACL-on-SQL-Admins: Security Team WriteDACL Over SQL Admins Group
**Difficulty**: Moderate | **Hops**: 2

```
l.fernandez --[MemberOf]--> GRP-IT-Security
  --[WriteDacl]--> GRP-Server-SQL-Admins

GRP-Server-SQL-Admins
  --[AdminTo]--> SQL-COREBANK-01, SQL-TRADING-01, SQL-REPORTING-01, SQL-RISK-01
```

**Narrative**: The security team was given WriteDACL on the SQL Admins group for "compliance review of DBA access." This means any security analyst can grant themselves or anyone else full control of all SQL servers.

**Choke point**: GRP-Server-SQL-Admins (3 paths converge here)

---

### Security-ReadLAPS-on-Servers: Security Team ReadLAPSPassword on All Servers
**Difficulty**: Common | **Hops**: 1

```
l.fernandez --[MemberOf]--> GRP-IT-Security
  --[ReadLAPSPassword]--> All computers in OU=Servers

(Read LAPS password for any server)
  --[AdminTo]--> Any server with LAPS deployed
```

**Narrative**: The security team was given LAPS read access on all servers for "incident response." This gives any security analyst local admin on every server in the environment.

**Multi-path user**: l.fernandez now appears in 4 paths

---

### Security-GenericWrite-on-IT-Users: Security Team GenericWrite Over IT Department Users
**Difficulty**: Moderate | **Hops**: 1

```
l.fernandez --[MemberOf]--> GRP-IT-Security
  --[GenericWrite]--> Users in OU=IT Department

(Modify user attributes: set SPN for Kerberoasting, change logon script, etc.)
  --> Targeted Kerberoast on any IT user
  --> Modify logon scripts for code execution
```

**Narrative**: The security team was delegated GenericWrite on IT user accounts for "security investigations" -- the ability to disable accounts, reset passwords, and manage attributes during incident response. This also enables setting SPNs on any IT user (targeted Kerberoasting) or modifying logon scripts.

**Multi-path user**: l.fernandez now appears in 4 paths

---

### SCCM-to-Monitoring-Server: SCCM Push Account Reaches Monitoring Infrastructure
**Difficulty**: Moderate | **Hops**: 2

```
svc_sccm_push
  --[GenericAll]--> MGMT-SIEM-01 (in OU=Servers, covered by misconfiguration)

MGMT-SIEM-01
  --[HasSession]--> svc_monitoring_prod

svc_monitoring_prod
  --[MemberOf]--> GRP-Helpdesk-L2
  --[ForceChangePassword]--> OU=Corporate Users, OU=Executives
```

**Narrative**: The SCCM push account has GenericAll on all servers (misconfiguration -- should be workstations only). This includes the SIEM server, where the monitoring service account has an active session. The monitoring service account is in the helpdesk group (another misconfiguration), creating a chain from SCCM to password resets.

**Choke point**: svc_monitoring_prod (3 paths converge here)

---

### ITOps-Indirect-to-HardeningGPO: IT Operations Chain to Workstation Hardening GPO
**Difficulty**: Advanced | **Hops**: 3

```
GRP-IT-Operations
  --[GenericAll]--> GRP-Backup-Operators
  
d.kowalski-t1adm --[MemberOf]--> GRP-Backup-Operators
  --[GenericWrite]--> GPO-SEC-WorkstationHardening

GPO-SEC-WorkstationHardening
  --[GPLink]--> OU=HQ Workstations, OU=Branch Workstations, OU=Kiosk Terminals
```

**Narrative**: d.kowalski-t1adm was added to Backup-Operators during a one-time deployment and also granted GenericWrite on the workstation hardening GPO for that same deployment. Neither permission was revoked. IT Operations controls the Backup-Operators group, giving them an indirect path to d.kowalski-t1adm and from there to the GPO.

**Choke point**: GPO-SEC-WorkstationHardening (2 paths converge here)
**Multi-path user**: d.kowalski-t1adm now appears in 4 paths

---

### WebAdmin-AdminTo-MarketingServer: Web Admin Session on Marketing Server
**Difficulty**: Common | **Hops**: 1

```
r.nakamura-t1adm
  --[AdminTo]--> WEB-MARKETING-01
  --[HasSession on]--> WEB-MARKETING-01
```

**Narrative**: The web admin legitimately manages the marketing website server. His session there creates a path for anyone with GenericAll on WEB-MARKETING-01 (GRP-Marketing-Users, from misconfiguration M02) to harvest his credentials and pivot to his GenericWrite on GRP-IT-Users.

**Multi-path user**: r.nakamura-t1adm now appears in 3 paths

---

### WebAdmin-Session-on-SharePoint: Web Admin Session on SharePoint Server
**Difficulty**: Moderate | **Hops**: 1

```
r.nakamura-t1adm
  --[HasSession on]--> APP-SHAREPOINT-01

(Reachable via SharePoint-WriteDACL-to-Tier0 path)
  s.okafor --> GRP-SharePoint-Admins --> AdminTo APP-SHAREPOINT-01
    --[HasSession]--> r.nakamura-t1adm
    --> GenericWrite on GRP-IT-Users (~250 members)
```

**Narrative**: The web admin manages the SharePoint web tier and has a session there. This means the SharePoint-WriteDACL attack path can harvest r.nakamura-t1adm's credentials, pivoting from SharePoint admin access to GenericWrite on the entire IT users group.

**Multi-path user**: r.nakamura-t1adm now appears in 3 paths

---

## Attack Path Summary Matrix

### By Target Type

#### Paths to Domain Admin (16 paths, ~20 named users, ~350+ via group membership)

| Path Name | Entry Point(s) | Hops | Method | Choke Point |
|---|---|---|---|---|
| Kerberoast-SQL-to-DA | j.patel, GRP-Helpdesk-L1 | 3 | Kerberoast → session harvest | m.chen-t1adm |
| Oracle-Admins-Control-DBA-Admin | GRP-Oracle-Admins | 2 | GenericAll on DBA admin → DA | m.chen-t1adm |
| SharePoint-WriteDACL-to-Tier0 | s.okafor, GRP-Marketing-Users | 4 | WriteDACL nesting → Tier 0 | d.kowalski-t1adm |
| SecurityTeam-WriteOwner-AuditGPO-to-DA | l.fernandez, GRP-IT-Security | 4 | WriteOwner GPO → DC code exec | -- |
| FileServer-Unconstrained-Delegation | Admins of FS-HQ-01 | 2 | Unconstrained delegation TGT capture | -- |
| Backup-Constrained-Delegation-to-DC | svc_backup_agent | 2 | Constrained delegation to DC CIFS | -- |
| Operations-Deep-Nesting-to-BuiltinAdmin | r.martinez, GRP-Operations-Managers | 5 | Deep nesting → BUILTIN\Admins | -- |
| CertTemplate-ESC1-SAN-Abuse | GRP-IT-Users (~250 users) | 2 | ESC1 cert template SAN | -- |
| CertTemplate-ESC4-WriteDACL | k.tanaka, GRP-Dev-Users | 3 | ESC4 template WriteDACL → PKINIT | -- |
| Workstation-Session-Hop-to-DA | a.brooks, GRP-Workstation-Admins-HQ | 3 | Session hopping workstations | WKS-HQ-00142 |
| Stale-ADConnect-DCSync | svc_adconnect_old | 1 | Orphaned DCSync | -- |
| Contractor-Group-Chain-to-DCSync | ext_accenture_rsingh | 3 | Group chain → DCSync | -- |
| ITOps-GPO-Write-to-DC-OU | GRP-IT-Operations | 2 | GPO GenericWrite → DC OU | -- |
| PKI-Shadow-Credentials-on-DC | GRP-PKI-Operators | 2 | Shadow credentials on DC | -- |
| Helpdesk-LAPS-to-DBA-Session | GRP-Helpdesk-L1 (LAPS on servers) | 2 | LAPS read → SQL server → DA session | m.chen-t1adm |
| RDP-Branch-to-DBA-Session | p.nguyen (branch RDP chain) | 4 | RDP → branch server → DBA session → DA | m.chen-t1adm |

#### Paths to Object Control Without DA (25 paths)

| Path Name | Entry Point(s) | Target Object(s) | Choke Point |
|---|---|---|---|
| Kerberoast-IIS-to-WebServer | Any auth user → svc_iis_portal | WEB-PORTAL-01, GRP-IT-Users | r.nakamura-t1adm |
| Helpdesk-Resets-CFO-Password | a.johnson, GRP-Helpdesk-L2 | c.whitfield (CFO), OU=Finance | -- |
| Stale-TmpAccount-Owns-SQLAdmins | tmp_migration2024 | GRP-Server-SQL-Admins, SQL servers | GRP-Server-SQL-Admins |
| IT-Security-WriteDACL-on-SQL-Admins | l.fernandez, GRP-IT-Security | GRP-Server-SQL-Admins, SQL servers | GRP-Server-SQL-Admins |
| Security-ReadLAPS-on-Servers | l.fernandez, GRP-IT-Security | All servers | -- |
| Security-GenericWrite-on-IT-Users | l.fernandez, GRP-IT-Security | Users in OU=IT Department | -- |
| Developer-RBCD-PaymentServer | e.singh, GRP-Dev-Users | APP-PAYMENT-01 | APP-PAYMENT-01 |
| Developer-Owns-PromotedProdServer | h.yamamoto | APP-PAYMENT-01, dev servers | APP-PAYMENT-01 |
| AppManager-Controls-AllAppServers | t.garcia, GRP-App-Owners | 4 app/web servers + GRP-App-Support | APP-PAYMENT-01 |
| RDP-Branch-Lateral-to-SQL | p.nguyen, GRP-Helpdesk-L1 | SQL-COREBANK-01 | -- |
| Contractor-Owns-Kiosk-GPO | b.rossi | GPO-APP-BranchKiosk, 200 kiosks | -- |
| SIDHistory-CrossDomain-Escalation | migrated_admin | Cross-domain objects | -- |
| Helpdesk-LAPS-Read-on-Servers | GRP-Helpdesk-L1 | All servers (LAPS) | -- |
| HR-Liaison-RBCD-on-HRServers | GRP-HR-IT-Liaison | HR servers, employee PII | -- |
| HR-Manager-Controls-IT-Users | n.williams, GRP-HR-Managers | Users in OU=IT Department | -- |
| Finance-GenericWrite-PayrollServer | v.hernandez, GRP-Finance-Users | APP-PAYROLL-01 | -- |
| BranchManager-Resets-ATM-ServiceAccount | g.thompson, GRP-Branch-Managers-BR1 | 300 branch users + svc_branch_atm | -- |
| Helpdesk-AdminTo-All-Workstations | GRP-Helpdesk-L1 (15 users) | 2,800 workstations | -- |
| DBA-Groups-Reset-BusinessUser-Passwords | GRP-Oracle-Admins, GRP-Server-SQL-Admins | DB servers + Finance/HR users | -- |
| Splunk-Contractor-to-Monitoring-Infra | ext_splunk_jdoe | SIEM → svc_monitoring_prod | svc_monitoring_prod |
| SCCM-to-Monitoring-Server | svc_sccm_push | SIEM → svc_monitoring_prod | svc_monitoring_prod |
| SCCM-PushAccount-GenericAll-Servers | svc_sccm_push | All workstations + servers | -- |
| ITDirector-Owns-Contractors-and-SVCs | j.morrison | 5 contractor/svc/tmp accounts | -- |
| ITOps-Controls-Support-and-Backup-Groups | GRP-IT-Operations | GRP-App-Support, GRP-Backup-Operators | -- |
| WebAdmin-Session-on-SharePoint | r.nakamura-t1adm session | GRP-IT-Users via r.nakamura-t1adm | r.nakamura-t1adm |

#### Paths to GPOs (10 paths)

| Path Name | Entry Point(s) | Target GPO | Choke Point |
|---|---|---|---|
| SecurityTeam-WriteOwner-AuditGPO | GRP-IT-Security | GPO-SEC-AuditPolicy | -- |
| ITOps-GenericWrite-DC-DeployGPO | GRP-IT-Operations | GPO-Tier0-SoftwareDeployment | -- |
| Contractor-Owns-Kiosk-GPO | b.rossi (disabled) | GPO-APP-BranchKiosk | -- |
| Developers-WriteDACL-SoftwareDeployGPO | GRP-Dev-Users (~40) | GPO-APP-SoftwareDeploy | -- |
| FinanceAdmins-Write-FinanceSoftwareGPO | GRP-Finance-Admins (3) | GPO-APP-FinanceSoftware | -- |
| NetworkVendor-Writes-VPNConfigGPO | ext_paloalto_mwilson | GPO-SEC-VPNConfig | -- |
| Helpdesk-WriteOwner-PasswordPolicyGPO | GRP-Helpdesk-L2 | GPO-SEC-PasswordPolicy | -- |
| SCCM-Admins-FullControl-HardeningGPO | GRP-SCCM-Admins (4) | GPO-SEC-WorkstationHardening | GPO-SEC-WorkstationHardening |
| ITOps-Indirect-to-HardeningGPO | GRP-IT-Operations → d.kowalski-t1adm | GPO-SEC-WorkstationHardening | GPO-SEC-WorkstationHardening |
| OrphanedDA-GenericWrite-DCLogonBannerGPO | m.petrov (regular user!) | GPO-SEC-DCLogonBanner | -- |
