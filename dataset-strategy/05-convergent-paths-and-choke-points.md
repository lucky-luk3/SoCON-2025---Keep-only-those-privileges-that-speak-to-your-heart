# 05 - Convergent Paths, Choke Points, and Multi-Path Users

This document defines two critical aspects of realism missing from isolated attack paths:

1. **Convergent attack paths**: Multiple independent entry points that converge at a shared node. Fixing that one node eliminates multiple attack paths simultaneously -- this is how real AD remediation prioritization works.

2. **Multi-path IT admins**: Privileged users who appear across many attack paths, making them high-value targets. In real environments, a single compromised IT admin account often opens 3-5 different escalation routes.

---

## Part 1: Convergent Paths and Choke Points

A **choke point** is a node where two or more independent attack paths converge. Remediating the choke point breaks all paths that flow through it.

### Choke Point 1: m.chen-t1adm (The Over-Privileged DBA Admin)

`m.chen-t1adm` is a Tier 1 DBA admin who was temporarily added to Domain Admins during an emergency SQL migration. He is reachable from **4 independent entry points**, all of which lead to DA through him.

```
ENTRY A: Kerberoast-SQL-to-DA
  j.patel --[GenericAll]--> svc_sqlserver_reporting --[Kerberoast]
    --> GRP-Server-SQL-Admins --[AdminTo]--> SQL-COREBANK-01
      --[HasSession]--> m.chen-t1adm ----+
                                          |
ENTRY B: Helpdesk-LAPS-to-DBA-Session     |
  GRP-Helpdesk-L1 --[ReadLAPSPassword]--> SQL-COREBANK-01
    --[AdminTo]--> SQL-COREBANK-01        |
      --[HasSession]--> m.chen-t1adm ----+
                                          |
ENTRY C: Oracle-Admins-Control-DBA-Admin  |    [NEW PATH]
  GRP-Oracle-Admins --[GenericAll]--> m.chen-t1adm
    (DBAs manage each other's admin accounts)
      --> m.chen-t1adm -------------------+
                                          |
ENTRY D: Branch-RDP-to-DBA-Session        |    [NEW PATH]
  p.nguyen --[CanRDP]--> WKS-BR1-00073   |
    --[HasSession]--> m.cohen-t1adm       |
      --[AdminTo]--> APP-BRANCHCORE-01    |
        --[HasSession]--> m.chen-t1adm ---+  (DBA logged in to check DB connection)
                                          |
                                          v
                                 m.chen-t1adm
                                 --[MemberOf]--> Domain Admins
                                 ==> DOMAIN COMPROMISE
```

**Remediation**: Remove `m.chen-t1adm` from Domain Admins --> breaks all 4 paths to DA.

**Why this is realistic**: DBA admins often get temporary DA for migrations, DBCC operations, or SQL upgrades. The "temporary" part is forgotten. Meanwhile, the DBA logs into multiple database servers, creating session exposure everywhere.

---

### Choke Point 2: GRP-Server-SQL-Admins (The Critical Group)

`GRP-Server-SQL-Admins` is reachable from **3 independent entry points** and grants `AdminTo` on all SQL servers (which host the most sensitive financial data).

```
ENTRY A: Stale-TmpAccount-Owns-SQLAdmins
  tmp_migration2024 --[Owns]--> GRP-Server-SQL-Admins
    (disabled account, but ownership persists)
    --[WriteDacl]--> GRP-Server-SQL-Admins -------+
                                                    |
ENTRY B: Kerberoast-SQL-to-DA                       |
  svc_sqlserver_reporting --[MemberOf]--> GRP-Server-SQL-Admins
    (Kerberoastable service account already inside) |
                                                    |
ENTRY C: IT-Security-WriteDACL-on-SQL-Admins        |   [NEW PATH]
  l.fernandez --[MemberOf]--> GRP-IT-Security       |
    --[WriteDacl]--> GRP-Server-SQL-Admins ---------+
    (Security team was given WriteDACL for           |
     "audit and compliance review" of DBA access)    |
                                                    |
                                                    v
                                          GRP-Server-SQL-Admins
                                          --[AdminTo]--> SQL-COREBANK-01
                                          --[AdminTo]--> SQL-TRADING-01
                                          --[AdminTo]--> SQL-REPORTING-01
                                          --[AdminTo]--> SQL-RISK-01
                                          ==> FULL CONTROL OF ALL SQL SERVERS
```

**Remediation**: Fix ACLs on `GRP-Server-SQL-Admins` (change ownership from tmp_migration2024, remove WriteDACL from GRP-IT-Security, remove svc_sqlserver_reporting membership) --> breaks all 3 entry points.

**Why this is realistic**: Critical admin groups accumulate ACLs over time. Each individual delegation "made sense" at the time. The security team's WriteDACL was for compliance auditing. The service account membership was for SQL Agent jobs. The temp account ownership was from the migration project.

---

### Choke Point 3: APP-PAYMENT-01 (The Crown Jewel Server)

The payment processing server is the most sensitive non-DC server. It is reachable from **3 independent entry points**.

```
ENTRY A: Developer-RBCD-PaymentServer
  e.singh --[MemberOf]--> GRP-Dev-Users
    --[GenericWrite]--> APP-PAYMENT-01 ----------+
    (RBCD attack via MachineAccountQuota)         |
                                                  |
ENTRY B: Developer-Owns-PromotedProdServer        |
  h.yamamoto --[GenericAll]--> APP-PAYMENT-01 ---+
    (Forgotten creator rights from staging)       |
                                                  |
ENTRY C: AppManager-to-PaymentServer              |  [NEW PATH]
  t.garcia --[MemberOf]--> GRP-App-Owners         |
    --[GenericAll]--> APP-PAYMENT-01 -------------+
    (App manager controls all app servers)        |
                                                  |
                                                  v
                                        APP-PAYMENT-01
                                        (Payment processing, PCI-DSS scope)
                                        --[HasSession]--> svc_payment_proc
                                        ==> PAYMENT SYSTEM COMPROMISE
```

**Remediation**: Fix ACLs on `APP-PAYMENT-01` (remove developer GenericWrite, transfer ownership, scope down GRP-App-Owners) --> breaks all 3 entry points to the payment system.

---

### Choke Point 4: svc_monitoring_prod (The Misplaced Service Account)

`svc_monitoring_prod` is in `GRP-Helpdesk-L2`, giving a monitoring service account the ability to reset passwords. It is reachable from **3 independent entry points**.

```
ENTRY A: Splunk-Contractor-to-Monitoring-Infra
  ext_splunk_jdoe --[AdminTo]--> MGMT-SIEM-01
    --[HasSession]--> svc_monitoring_prod --------+
                                                   |
ENTRY B: SCCM-to-Monitoring-Server                 |  [NEW PATH]
  svc_sccm_push --[GenericAll]--> MGMT-SIEM-01    |
    --[HasSession]--> svc_monitoring_prod ---------+
    (SCCM has GenericAll on all servers            |
     including management servers)                 |
                                                   |
ENTRY C: ITOps-to-Monitoring-via-Backup            |  [NEW PATH]
  GRP-IT-Operations --[GenericAll]--> GRP-Backup-Operators
    --[AdminTo]--> MGMT-SYSLOG-01                 |
      --[HasSession]--> svc_monitoring_prod ------+
      (Monitoring agent runs on syslog server too) |
                                                   |
                                                   v
                                         svc_monitoring_prod
                                         --[MemberOf]--> GRP-Helpdesk-L2
                                         --[ForceChangePassword]--> OU=Corporate Users
                                         --[ForceChangePassword]--> OU=Executives
                                         ==> PASSWORD RESET ON ANY BUSINESS USER
```

**Remediation**: Remove `svc_monitoring_prod` from `GRP-Helpdesk-L2` --> breaks all 3 paths from monitoring infrastructure to password reset capability.

**Why this is realistic**: When the monitoring system was set up, it needed to "validate that password resets work" as part of a health check. Someone added it to the helpdesk group. The monitoring service runs on multiple servers, creating many entry points to the same misplaced service account.

---

### Choke Point 5: WKS-HQ-00142 (The Meeting Room Workstation)

The shared meeting room workstation has sessions from the CFO and a Tier 0 admin. It is reachable from **3 independent entry points**.

```
ENTRY A: Workstation-Session-Hop-to-DA
  a.brooks --[MemberOf]--> GRP-Workstation-Admins-HQ
    --[AdminTo]--> WKS-HQ-00142 ---------+
                                          |
ENTRY B: SCCM-Admin-to-MeetingRoom       |  [NEW PATH]
  GRP-SCCM-Admins --[GenericAll on GPO]--> GPO-SEC-WorkstationHardening
    --[GPLink]--> OU=HQ Workstations      |
      --> Code exec on WKS-HQ-00142 -----+
                                          |
ENTRY C: Helpdesk-LAPS-to-MeetingRoom    |  [NEW PATH]
  GRP-Helpdesk-L1 --[ReadLAPSPassword]--> WKS-HQ-00142
    --[AdminTo]--> WKS-HQ-00142 ---------+
                                          |
                                          v
                                WKS-HQ-00142
                                --[HasSession]--> c.whitfield (CFO)
                                --[HasSession]--> j.morrison-t0adm (!)
                                ==> PATH TO DOMAIN ADMIN
```

**Remediation**: Clear sessions on `WKS-HQ-00142` + enforce tiered admin model (Tier 0 admins never log into Tier 2 machines) --> breaks all 3 paths.

---

### Choke Point 6: GPO-SEC-WorkstationHardening (The Tier 2 Master GPO)

This GPO applies to all workstations and kiosks (~2,800 machines). It is reachable from **2 independent entry points** and affects the entire Tier 2.

```
ENTRY A: SCCM-Admins-FullControl-HardeningGPO
  GRP-SCCM-Admins (4 members)
    --[GenericAll]--> GPO-SEC-WorkstationHardening ---+
                                                       |
ENTRY B: ITOps-Indirect-to-HardeningGPO               |  [NEW PATH]
  GRP-IT-Operations --[GenericAll]--> GRP-Backup-Operators
    GRP-Backup-Operators has member: d.kowalski-t1adm  |
      d.kowalski-t1adm --[GenericWrite]-->             |
        GPO-SEC-WorkstationHardening -----------------+
      (App admin was given write for a one-time        |
       deployment, never revoked)                      |
                                                       |
                                                       v
                                     GPO-SEC-WorkstationHardening
                                     --[GPLink]--> OU=HQ Workstations
                                     --[GPLink]--> OU=Branch Workstations
                                     --[GPLink]--> OU=Kiosk Terminals
                                     ==> CODE EXECUTION ON 2,800 MACHINES
```

**Remediation**: Fix ACLs on `GPO-SEC-WorkstationHardening` (remove GenericAll from SCCM-Admins, remove GenericWrite from d.kowalski-t1adm) --> eliminates both paths to Tier 2 mass compromise.

---

## Choke Point Summary

| Choke Point | Type | Paths Through It | Remediation |
|---|---|---|---|
| `m.chen-t1adm` | User (T1 Admin) | 4 paths to DA | Remove from Domain Admins |
| `GRP-Server-SQL-Admins` | Group | 3 paths to all SQL servers | Fix ownership + ACLs + membership |
| `APP-PAYMENT-01` | Computer | 3 paths to payment system | Fix ACLs (GenericWrite, GenericAll, ownership) |
| `svc_monitoring_prod` | Service Account | 3 paths to password resets | Remove from GRP-Helpdesk-L2 |
| `WKS-HQ-00142` | Computer | 3 paths to DA (via sessions) | Clear sessions + enforce tiered admin |
| `GPO-SEC-WorkstationHardening` | GPO | 2 paths to 2,800 machines | Fix GPO ACLs |

---

## Part 2: Multi-Path IT Admins

In real environments, the most dangerous accounts are not the ones in a single attack path -- they are the ones that appear across **many** paths. These users are high-value targets because compromising them opens multiple doors.

### m.chen-t1adm (Tier 1 DBA Admin) -- 5 paths

The senior DBA is the single most over-exposed admin account in the environment.

| Path | Role in Path | Entry Point |
|---|---|---|
| Kerberoast-SQL-to-DA | Session on SQL-COREBANK-01, member of DA | svc_sqlserver_reporting (Kerberoast) |
| Helpdesk-LAPS-to-DBA-Session | Session on SQL-COREBANK-01 | GRP-Helpdesk-L1 (LAPS on servers) |
| Oracle-Admins-Control-DBA-Admin | Target of GenericAll from GRP-Oracle-Admins | GRP-Oracle-Admins (DBA cross-management) |
| RDP-Branch-to-DBA-Session | Session on APP-BRANCHCORE-01 | p.nguyen (branch RDP chain) |
| DBA-Groups-Reset-BusinessUser-Passwords | Member of GRP-Server-SQL-Admins | Any SQL Admin group member |

**Why so many paths**: He logs into SQL-COREBANK-01 (main production DB), APP-BRANCHCORE-01 (to check branch DB connections), and is managed by the Oracle DBA group (cross-DBA team management). His DA membership makes every one of these a full domain compromise path.

---

### d.kowalski-t1adm (Tier 1 App Admin) -- 4 paths

The application administrator manages the entire application layer and has accumulated permissions across Tier 1.

| Path | Role in Path | Entry Point |
|---|---|---|
| SharePoint-WriteDACL-to-Tier0 | WriteDACL on GRP-Tier0-Admins, session on APP-SHAREPOINT-01 | s.okafor (marketing, WriteDACL chain) |
| AppManager-Controls-AllAppServers | Session on APP-PAYMENT-01 (app admin maintains payment server) | t.garcia (app manager GenericAll) |
| ITOps-Indirect-to-HardeningGPO | GenericWrite on GPO-SEC-WorkstationHardening (one-time deployment, never revoked) | GRP-IT-Operations (via GRP-Backup-Operators) |
| RDP-Branch-Lateral-to-SQL | Session on APP-BRANCHCORE-01 (manages branch app server) | p.nguyen (branch RDP chain) |

**Why so many paths**: App admins touch many servers. Each server he logs into becomes a stepping stone. His WriteDACL on Tier 0 (from AD restructuring) and GenericWrite on the hardening GPO (from a deployment project) were never cleaned up.

---

### l.fernandez (IT Security Analyst) -- 4 paths

The security analyst was given broad access for "incident response and compliance." Each permission created a different attack path.

| Path | Role in Path | Entry Point |
|---|---|---|
| SecurityTeam-WriteOwner-AuditGPO-to-DA | WriteOwner on GPO-SEC-AuditPolicy linked to Tier 0 | Direct (GRP-IT-Security) |
| IT-Security-WriteDACL-on-SQL-Admins | WriteDACL on GRP-Server-SQL-Admins (compliance review) | Direct (GRP-IT-Security) |
| Security-ReadLAPS-on-Servers | ReadLAPSPassword on all servers (incident response) | Direct (GRP-IT-Security) |
| Security-GenericWrite-on-Users | GenericWrite on user accounts in OU=IT Department (for security investigations -- disable accounts, reset passwords) | Direct (GRP-IT-Security) |

**Why so many paths**: Security teams often argue they need broad access for rapid incident response. Each permission is defensible in isolation, but together they make the security team a Tier 0-equivalent attack surface. The irony: the defenders have become the vulnerability.

---

### j.morrison-t0adm (IT Director's Tier 0 Admin) -- 3 paths

The IT director's Tier 0 admin account is supposed to be used only for DC management. In practice, it leaks into lower tiers.

| Path | Role in Path | Entry Point |
|---|---|---|
| Workstation-Session-Hop-to-DA | Session on WKS-HQ-00001 (CFO workstation, broke tiered model) | a.brooks (workstation admin) |
| T0Admin-Session-on-DC | Session on DC-HQ-01 (legitimate, but if DC is compromised via GPO paths...) | ITOps-GPO-Write-to-DC-OU, SecurityTeam-WriteOwner-AuditGPO-to-DA |
| T0Admin-Session-on-MeetingRoom | Session on WKS-HQ-00142 (logged in to fix CFO's issue, forgot to log off) | a.brooks, GRP-Helpdesk-L1 (LAPS), GRP-SCCM-Admins (GPO) |

**Why so many paths**: The IT Director uses his T0 admin for "quick fixes" on Tier 2 workstations, violating the tiered admin model. His session on the meeting room workstation is the most dangerous -- it creates a direct bridge from Tier 2 to Domain Admin.

---

### a.brooks (Helpdesk L1) -- 3 paths

A helpdesk L1 technician who is a common starting point for multiple chains.

| Path | Role in Path | Entry Point |
|---|---|---|
| Workstation-Session-Hop-to-DA | AdminTo on WKS-HQ-00142 (meeting room) | Direct (GRP-Workstation-Admins-HQ) |
| Helpdesk-AdminTo-All-Workstations | AdminTo on 2,800 workstations | Direct (GRP-Helpdesk-L1) |
| Helpdesk-LAPS-Read-on-Servers | ReadLAPSPassword on servers (over-delegated) | Direct (GRP-Helpdesk-L1) |

**Why so many paths**: Helpdesk L1 is typically the lowest tier of IT staff, but their broad workstation access (legitimate) combined with over-delegated LAPS access (misconfiguration) makes them a starting point for multiple escalation routes.

---

### r.nakamura-t1adm (Tier 1 Web Admin) -- 3 paths

The web server administrator manages web infrastructure but has accumulated extra permissions.

| Path | Role in Path | Entry Point |
|---|---|---|
| Kerberoast-IIS-to-WebServer | Session on WEB-PORTAL-01, GenericWrite on GRP-IT-Users | svc_iis_portal (Kerberoast) |
| WebAdmin-AdminTo-MarketingServer | AdminTo on WEB-MARKETING-01 (legitimate web admin duty) + session there | GRP-Marketing-Users GenericAll (misconfiguration) |
| WebAdmin-Session-on-SharePoint | Session on APP-SHAREPOINT-01 (manages SharePoint web tier) | SharePoint-WriteDACL-to-Tier0 chain |

**Why so many paths**: Web admins log into multiple web/app servers. Each server is a potential session-harvesting point. His GenericWrite on GRP-IT-Users (to manage web app access groups) creates an additional privilege escalation risk.

---

### ext_accenture_rsingh (External Contractor) -- 3 paths

An external Accenture consultant who was given access for a project and accumulated permissions through nested groups.

| Path | Role in Path | Entry Point |
|---|---|---|
| Contractor-Group-Chain-to-DCSync | Member of GRP-Vendor-IT-Support --> GRP-AD-Monitoring --> GenericAll on GRP-Directory-Replication | Direct (vendor onboarding) |
| Contractor-to-Monitoring-Infra | GRP-Vendor-IT-Support nested into GRP-AD-Monitoring gives read access to monitoring dashboards on MGMT-SIEM-01 | Direct (vendor access) |
| ITDirector-Owns-Contractors-and-SVCs | Owned by j.morrison (IT Director created the account) | j.morrison (creator rights) |

**Why so many paths**: External contractors are given access through vendor groups that get nested into internal groups. No one reviews these cross-group memberships. The contractor's account is also owned by the IT Director, creating an additional path.

---

## Multi-Path User Summary

| User | Paths | Highest Impact | Primary Risk |
|---|---|---|---|
| `m.chen-t1adm` | 5 | Domain Admin | DA membership + sessions on 2+ servers |
| `d.kowalski-t1adm` | 4 | Tier 0 + Tier 2 mass | WriteDACL on Tier 0 + GPO write on Tier 2 |
| `l.fernandez` | 4 | Domain Admin + all SQL | Security team over-access |
| `j.morrison-t0adm` | 3 | Domain Admin | Sessions on Tier 2 workstations (breaks tiered model) |
| `a.brooks` | 3 | Domain Admin (via session chain) | Broad Tier 2 access + LAPS on servers |
| `r.nakamura-t1adm` | 3 | GRP-IT-Users modification | Sessions on 3 web/app servers |
| `ext_accenture_rsingh` | 3 | DCSync | Vendor nesting into AD Monitoring |

---

## Convergent Path Diagram

This shows how multiple independent attack paths flow through shared choke points:

```
                           DOMAIN ADMINS
                                |
              +-----------------+-----------------+
              |                 |                 |
       m.chen-t1adm    j.morrison-t0adm   svc_adconnect_old
       (CHOKE POINT 1)  (session abuse)    (orphaned DCSync)
        /  |  |  \            |
       /   |  |   \     WKS-HQ-00142
      /    |  |    \    (CHOKE POINT 5)
     /     |  |     \    /    |    \
    /      |  |      \  /     |     \
Kerbero  LAPS Oracle  Branch SCCM  Helpdesk
ast-SQL  Read  Admin  RDP   GPO    LAPS
         |     GenAll  chain  exec  read
         |                   
   SQL-COREBANK-01           
         |                   
   GRP-Server-SQL-Admins     
   (CHOKE POINT 2)           
    /       |       \         
   /        |        \        
tmp_migr  svc_sql   l.fernandez
ation2024 reporting  WriteDACL
(Owns)   (Kerbero-  (Security
          astable)   audit)

   APP-PAYMENT-01
   (CHOKE POINT 3)
    /      |      \
   /       |       \
e.singh  h.yamam  t.garcia
(RBCD)   (Owns)   (GenAll)
Dev      Dev      App Mgr

   svc_monitoring_prod
   (CHOKE POINT 4)
    /      |      \
   /       |       \
Splunk   SCCM     ITOps
vendor   push     Backup
ext_spl  svc_     chain
unk_jd   sccm_
```
