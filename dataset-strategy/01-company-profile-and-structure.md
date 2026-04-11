# 01 - Company Profile and AD Structure

## Fictional Company: Meridian International Bank (MIB)

**Domain**: `MERIDIAN.LOCAL`
**Domain SID prefix**: `S-1-5-21-3218743100-2847519641-1740010845`
**Industry**: Financial services (retail banking, investment, insurance)
**Employees**: ~2,500 staff across 6 departments
**IT footprint**: ~400 servers, ~2,800 workstations, 4 physical sites

This company was chosen because financial institutions have complex AD structures with strict regulatory requirements (PCI-DSS, SOX), tiered administration, and a broad mix of legacy and modern systems -- making them fertile ground for realistic misconfigurations.

---

## Organizational Chart

```
CEO
 |
 +-- CFO (Finance & Accounting)
 +-- CTO (IT & Engineering)
 |    +-- VP Infrastructure
 |    +-- VP Software Engineering
 |    +-- VP Cybersecurity (CISO)
 +-- COO (Operations & Branches)
 +-- CLO (Legal & Compliance)
 +-- CHRO (Human Resources)
 +-- CMO (Marketing & Communications)
```

---

## Active Directory OU Structure

```
DC=MERIDIAN,DC=LOCAL
 |
 +-- OU=Tier 0
 |    +-- OU=Domain Controllers
 |    +-- OU=Tier0 Admins
 |    +-- OU=Tier0 Servers
 |    +-- OU=Tier0 Service Accounts
 |
 +-- OU=Tier 1
 |    +-- OU=Servers
 |    |    +-- OU=Database Servers
 |    |    +-- OU=Application Servers
 |    |    +-- OU=File Servers
 |    |    +-- OU=Mail Servers
 |    |    +-- OU=Web Servers
 |    |    +-- OU=Backup Servers
 |    |    +-- OU=SCCM Servers
 |    |    +-- OU=Certificate Servers
 |    +-- OU=Tier1 Admins
 |    +-- OU=Tier1 Service Accounts
 |
 +-- OU=Tier 2
 |    +-- OU=Workstations
 |    |    +-- OU=HQ Workstations
 |    |    +-- OU=Branch Workstations
 |    |    +-- OU=Developer Workstations
 |    |    +-- OU=Kiosk Terminals
 |    +-- OU=Tier2 Admins
 |
 +-- OU=Corporate Users
 |    +-- OU=IT Department
 |    +-- OU=Finance
 |    +-- OU=Human Resources
 |    +-- OU=Legal
 |    +-- OU=Operations
 |    +-- OU=Marketing
 |    +-- OU=Executives
 |
 +-- OU=Groups
 |    +-- OU=Security Groups
 |    +-- OU=Distribution Groups
 |    +-- OU=Role Groups
 |    +-- OU=Application Groups
 |
 +-- OU=Service Accounts
 |    +-- OU=SQL Service Accounts
 |    +-- OU=Web Service Accounts
 |    +-- OU=Backup Service Accounts
 |    +-- OU=Monitoring Service Accounts
 |
 +-- OU=Disabled Accounts
 +-- OU=Staging
```

---

## Naming Conventions

### Users (samAccountName)

| Pattern | Example | Description |
|---|---|---|
| `f.lastname` | `j.morrison` | Standard employee |
| `f.lastname-adm` | `j.morrison-adm` | Tier 2 admin account |
| `f.lastname-t1adm` | `j.morrison-t1adm` | Tier 1 admin account |
| `f.lastname-t0adm` | `j.morrison-t0adm` | Tier 0 admin account |
| `svc_<app>_<role>` | `svc_oracle_backup` | Service account |
| `tmp_<purpose>` | `tmp_migration2024` | Temporary account (often forgotten) |
| `ext_<vendor>_<name>` | `ext_accenture_rsingh` | External contractor |

**Display Name Format**: `First Last` (e.g., `James Morrison`)
**Email Format**: `first.last@meridianbank.com`
**UPN Format**: `f.lastname@MERIDIAN.LOCAL`

### Computers

| Pattern | Example | Role |
|---|---|---|
| `DC-<SITE>-<NN>` | `DC-HQ-01` | Domain Controller |
| `YOURCOMPANY-CA-<NN>` | `MIB-CA-01` | Certificate Authority |
| `SQL-<APP>-<NN>` | `SQL-COREBANK-01` | SQL Server |
| `ORA-<APP>-<NN>` | `ORA-TRADING-01` | Oracle Server |
| `APP-<NAME>-<NN>` | `APP-PAYMENT-01` | Application Server |
| `WEB-<NAME>-<NN>` | `WEB-PORTAL-01` | Web Server |
| `FS-<SITE>-<NN>` | `FS-HQ-01` | File Server |
| `BKP-<SITE>-<NN>` | `BKP-HQ-01` | Backup Server |
| `EXC-<SITE>-<NN>` | `EXC-HQ-01` | Exchange Server |
| `SCCM-<NN>` | `SCCM-01` | SCCM Server |
| `WKS-<SITE>-<NNNNN>` | `WKS-HQ-00142` | Workstation |
| `DEV-<SITE>-<NNNNN>` | `DEV-HQ-00023` | Developer Workstation |
| `KIOSK-<SITE>-<NNN>` | `KIOSK-BR1-005` | Kiosk Terminal |
| `DVLP-<APP>-<NN>` | `DVLP-COREBANK-01` | Dev/Test Server |
| `MGMT-<FUNC>-<NN>` | `MGMT-SIEM-01` | Management Server |

### Groups

| Pattern | Example | Purpose |
|---|---|---|
| `GRP-<DEPT>-Users` | `GRP-IT-Users` | Department membership |
| `GRP-<APP>-Admins` | `GRP-Oracle-Admins` | Application admin role |
| `GRP-<APP>-Users` | `GRP-CoreBanking-Users` | Application access |
| `GRP-Server-<ROLE>-Admins` | `GRP-Server-SQL-Admins` | Server admin role |
| `GRP-Workstation-Admins-<SITE>` | `GRP-Workstation-Admins-HQ` | Local admin rights |
| `GRP-Helpdesk-<TIER>` | `GRP-Helpdesk-L1` | Helpdesk tiers |
| `GRP-VPN-<LEVEL>` | `GRP-VPN-FullAccess` | VPN access levels |
| `DL-<NAME>` | `DL-Finance-All` | Distribution list |
| `ROL-<FUNCTION>` | `ROL-PasswordReset` | Role-based group |
| `PAG-<APP>-<PERM>` | `PAG-SharePoint-FullControl` | Privileged access group |

### GPOs

| Pattern | Example | Purpose |
|---|---|---|
| `GPO-<SCOPE>-<FUNCTION>` | `GPO-Tier0-LogonRestrictions` | Tiered GPO |
| `GPO-SEC-<POLICY>` | `GPO-SEC-PasswordPolicy` | Security GPO |
| `GPO-APP-<NAME>` | `GPO-APP-OfficeDeploy` | Application GPO |

---

## Sites and Subnets

| Site Code | Location | Description |
|---|---|---|
| `HQ` | New York, NY | Global headquarters, data center |
| `BR1` | Chicago, IL | Regional branch, 300 employees |
| `BR2` | Miami, FL | Regional branch, 200 employees |
| `DR` | Dallas, TX | Disaster recovery site |

---

## User Population Summary

| Department | Approx. Users | Roles |
|---|---|---|
| IT & Engineering | ~250 | Sysadmins, DBAs, developers, helpdesk, security |
| Finance & Accounting | ~400 | Accountants, analysts, controllers, auditors |
| Operations | ~1,200 | Tellers, branch managers, loan officers, operations |
| Human Resources | ~100 | HR generalists, recruiters, benefits admins |
| Legal & Compliance | ~80 | Lawyers, compliance officers, risk analysts |
| Marketing | ~70 | Marketing managers, content creators, analysts |
| Executives | ~20 | C-suite, VPs, directors |
| Contractors/External | ~80 | Various vendor staff |
| **Service Accounts** | ~120 | Automated processes, applications |
| **Disabled/Stale** | ~200 | Former employees, expired contractors |

---

## Domain Functional Level and Configuration

- **Forest/Domain Functional Level**: Windows Server 2016
- **Domain Controllers**: 4 (2 at HQ, 1 at BR1, 1 at DR)
- **KRBTGT password**: Not rotated in 2+ years (misconfiguration)
- **Machine Account Quota**: 10 (default -- misconfiguration)
- **Password Policy**: minlength=8, complexity=on, lockout=5 attempts / 30min
- **Fine-Grained Password Policies**: Only for Tier 0 (the rest use domain default)
- **LAPS**: Deployed on workstations, NOT on servers (misconfiguration)
- **gMSA**: Used by some newer services, but legacy service accounts remain
- **AdminSDHolder**: Default, but some accounts have adminCount=1 without being in protected groups (orphaned)
