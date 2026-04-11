# AD Attack Dataset Strategy - Overview

## Goal

Create a realistic Active Directory dataset in SharpHound output format that simulates a real company environment with embedded attack paths -- both common and advanced. The dataset serves as training material for blue teams, a test bed for attack path analysis tools, and a demonstration of how misconfigurations compound into full domain compromise.

---

## Design Principles

1. **Realism first**: Names, structure, and relationships should look like a real financial institution. A defender reviewing the data should feel like they are looking at a real SharpHound collection.

2. **Name-based detectability**: Many misconfigurations should be identifiable by examining the names of the principals and targets involved. "Database admins resetting HR passwords" should stand out to a reviewer.

3. **Layered difficulty**: Attack paths range from trivially detectable (one-hop, obvious by name) to deeply hidden (multi-hop, nested groups, cross-tier chains). This allows testing tools and analysts at multiple skill levels.

4. **Noise ratio**: The majority of the data (~95%) should be correctly configured. The misconfigurations should be needles in a haystack, not a broken mess.

5. **Compound paths**: Some misconfigurations are only dangerous when combined. A Kerberoastable service account is risk. That same account in a group with AdminTo on a server with an admin session is a full chain. The dataset should demonstrate how individually "acceptable" risks compound.

---

## Document Index

| Document | Description |
|---|---|
| [01 - Company Profile and Structure](01-company-profile-and-structure.md) | Fictional company definition, OU tree, naming conventions, user population, sites |
| [02 - Attack Paths Catalog](02-attack-paths-catalog.md) | 51 attack paths across 14 categories with convergent paths and choke points |
| [03 - Misconfigurations by Design](03-misconfigurations-by-design.md) | 18 misconfiguration categories with specific objects, detection guidance, and a compound heat map |
| [04 - SharpHound Output Mapping](04-sharphound-output-mapping.md) | JSON schema reference for all 7 SharpHound files, SID assignment plan, and phased data generation strategy |
| [05 - Convergent Paths and Choke Points](05-convergent-paths-and-choke-points.md) | 6 choke points where multiple paths converge, 7 multi-path IT admins with 3-5 paths each |

---

## Key Statistics

| Metric | Value |
|---|---|
| Total users | ~2,700 |
| Total computers | ~3,200 |
| Total groups | ~350 |
| Total attack paths | 51 |
| -- Paths to Domain Admin | 16 |
| -- Paths to object control (no DA) | 25 |
| -- Paths to GPOs | 10 |
| Attack path categories | 14 |
| Misconfiguration types | 18 |
| Convergent choke points | 6 |
| Multi-path IT admins (3+ paths each) | 7 |
| Named users with path to DA | ~20 individuals |
| Users with path to DA via groups | ~350+ |
| Hops range | 1 to 5+ |

---

## Attack Path Categories

| Category | Paths | Key Techniques |
|---|---|---|
| Kerberoasting Chains | 2 | SPN cracking, service account abuse |
| ACL Abuse Chains | 4 | ForceChangePassword, WriteDACL, WriteOwner, Owns |
| Delegation Abuse | 3 | Unconstrained, constrained, RBCD |
| Group Nesting Abuse | 2 | Deep nesting, circular nesting |
| AD CS Abuse | 2 | ESC1 (SAN), ESC4 (template ACL) |
| Session Harvesting | 2 | Session hopping, RDP lateral movement |
| DCSync / Replication | 2 | Orphaned replication rights, group chain to DCSync |
| GPO Abuse | 8 | GPO write/own on DC OU, workstation, VPN, password policy GPOs |
| Trusts / SIDHistory | 1 | Legacy SID history from migration |
| LAPS Abuse | 1 | Over-delegated LAPS read rights |
| Shadow Admins | 2 | WriteAccountRestrictions, AddKeyCredentialLink |
| Object Control (no DA) | 11 | User-to-user, user-to-server, group-to-group control |
| Service Account Blast Radius | 3 | SCCM, monitoring, backup service over-privilege |
| Convergent / Choke Point Paths | 9 | New connections creating shared nodes across independent paths |

---

## Named Objects Quick Reference

### Key Users (Attack Path Participants)

| samAccountName | Role | Involved In |
|---|---|---|
| `j.morrison` / `j.morrison-t0adm` | IT Director | Workstation-Session-Hop-to-DA, ITDirector-Owns-Contractors-and-SVCs |
| `j.patel` | IT Helpdesk | Kerberoast-SQL-to-DA (entry point) |
| `a.johnson` | Helpdesk L2 | Helpdesk-Resets-CFO-Password |
| `s.okafor` | Marketing Analyst | SharePoint-WriteDACL-to-Tier0 (entry point) |
| `c.whitfield` | CFO | Helpdesk-Resets-CFO-Password, Workstation-Session-Hop-to-DA |
| `t.blackwell` | CEO | Helpdesk can reset password (misconfiguration) |
| `l.fernandez` | IT Security Analyst | SecurityTeam-WriteOwner-AuditGPO-to-DA |
| `m.chen-t1adm` | Tier 1 DBA Admin | Kerberoast-SQL-to-DA (T1 admin in DA) |
| `r.nakamura-t1adm` | Tier 1 Web Admin | Kerberoast-IIS-to-WebServer, adminCount orphan |
| `d.kowalski-t1adm` | Tier 1 App Admin | SharePoint-WriteDACL-to-Tier0 |
| `a.brooks` | Helpdesk L1 | Workstation-Session-Hop-to-DA (entry point) |
| `p.nguyen` | IT Support | RDP-Branch-Lateral-to-SQL |
| `m.cohen-t1adm` | Branch IT Admin | RDP-Branch-Lateral-to-SQL |
| `r.martinez` | Operations Manager | Operations-Deep-Nesting-to-BuiltinAdmin |
| `e.singh` | Developer | Developer-RBCD-PaymentServer |
| `k.tanaka` | Developer | CertTemplate-ESC4-WriteDACL |
| `n.williams` | HR Manager | HR-Manager-Controls-IT-Users |
| `v.hernandez` | Finance Analyst | Finance-GenericWrite-PayrollServer |
| `h.yamamoto` | Senior Developer | Developer-Owns-PromotedProdServer |
| `g.thompson` | Branch Manager BR1 | BranchManager-Resets-ATM-ServiceAccount |
| `t.garcia` | Application Manager | AppManager-Controls-AllAppServers |
| `b.rossi` | Former contractor (disabled) | Contractor-Owns-Kiosk-GPO |
| `d.park` | Former DBA (disabled) | Stale account, still in GRP-Oracle-Admins |
| `m.petrov` | Regular user | OrphanedDA-GenericWrite-DCLogonBannerGPO, adminCount orphan |
| `ext_accenture_rsingh` | External Contractor | Contractor-Group-Chain-to-DCSync |
| `ext_splunk_jdoe` | Splunk Vendor | Splunk-Contractor-to-Monitoring-Infra |
| `ext_paloalto_mwilson` | Palo Alto Vendor | NetworkVendor-Writes-VPNConfigGPO |

### Key Service Accounts

| samAccountName | Issue | Path |
|---|---|---|
| `svc_sqlserver_reporting` | Kerberoastable, PwdNeverExpires | Kerberoast-SQL-to-DA |
| `svc_iis_portal` | SPN, PwdNeverExpires | Kerberoast-IIS-to-WebServer |
| `svc_backup_agent` | Constrained deleg to DC CIFS, VPN group | Backup-Constrained-Delegation-to-DC |
| `svc_adconnect_old` | DCSync, stale, enabled | Stale-ADConnect-DCSync |
| `svc_corebank_prod` | In SQL Admins group | RDP-Branch-Lateral-to-SQL |
| `svc_sccm_push` | GenericAll on all workstations AND servers | SCCM-PushAccount-GenericAll-Servers |
| `svc_monitoring_prod` | In Helpdesk L2 group (can reset passwords) | Splunk-Contractor-to-Monitoring-Infra |
| `svc_oracle_backup` | PwdNeverExpires, weak | Password weakness |
| `svc_oracle_finance` | In OU=Finance, trigger for DBA over-delegation | DBA-Groups-Reset-BusinessUser-Passwords |
| `svc_branch_atm` | In branch OU, resetable by branch manager | BranchManager-Resets-ATM-ServiceAccount |
| `svc_exchange_old` | adminCount orphan | Stale adminCount |

### Key Computers

| Name | Role | Path |
|---|---|---|
| `DC-HQ-01`, `DC-HQ-02` | Domain Controllers | Backup-Constrained-Delegation-to-DC, ITOps-GPO-Write-to-DC-OU, PKI-Shadow-Credentials-on-DC |
| `DC-BR1-01`, `DC-DR-01` | Domain Controllers | Various |
| `SQL-COREBANK-01` | Core Banking SQL | Kerberoast-SQL-to-DA, RDP-Branch-Lateral-to-SQL |
| `SQL-TRADING-01` | Trading SQL | Stale-TmpAccount-Owns-SQLAdmins |
| `ORA-TRADING-01` | Oracle Trading | Stale-TmpAccount-Owns-SQLAdmins |
| `WEB-PORTAL-01` | Customer Portal IIS | Kerberoast-IIS-to-WebServer |
| `WEB-MARKETING-01` | Marketing Website | Marketing-GenericAll (misconfiguration) |
| `APP-PAYMENT-01` | Payment Processing | Developer-RBCD-PaymentServer, Developer-Owns-PromotedProdServer |
| `APP-PAYROLL-01` | Payroll Application | Finance-GenericWrite-PayrollServer |
| `APP-SHAREPOINT-01` | SharePoint | SharePoint-WriteDACL-to-Tier0 |
| `APP-BRANCHCORE-01` | Branch Core Banking | RDP-Branch-Lateral-to-SQL |
| `APP-LEGACY-01` | Unknown legacy app | Unconstrained delegation |
| `FS-HQ-01` | HQ File Server | FileServer-Unconstrained-Delegation |
| `BKP-HQ-01` | Backup Server | ITOps-Controls-Support-and-Backup-Groups |
| `MIB-CA-01` | Certificate Authority | CertTemplate-ESC1-SAN-Abuse, CertTemplate-ESC4-WriteDACL |
| `MGMT-SIEM-01` | SIEM Server | Splunk-Contractor-to-Monitoring-Infra |
| `MGMT-SCCM-01` | SCCM Server | Splunk-Contractor-to-Monitoring-Infra |
| `WKS-HQ-00142` | Meeting room workstation | Workstation-Session-Hop-to-DA |
| `WKS-HQ-00001` | CFO workstation | Workstation-Session-Hop-to-DA |

### Key Groups

| Name | Purpose | Path |
|---|---|---|
| `GRP-Helpdesk-L1` | Helpdesk tier 1 | Helpdesk-Resets-CFO-Password, Workstation-Session-Hop-to-DA, Helpdesk-LAPS-Read-on-Servers, Helpdesk-AdminTo-All-Workstations |
| `GRP-Helpdesk-L2` | Helpdesk tier 2 | Helpdesk-Resets-CFO-Password, Helpdesk-WriteOwner-PasswordPolicyGPO |
| `GRP-Server-SQL-Admins` | SQL Server admins | Kerberoast-SQL-to-DA, Stale-TmpAccount-Owns-SQLAdmins |
| `GRP-Oracle-Admins` | Oracle DB admins | DBA-Groups-Reset-BusinessUser-Passwords |
| `GRP-IT-Users` | All IT staff (~250) | CertTemplate-ESC1-SAN-Abuse |
| `GRP-IT-Security` | Security team | SecurityTeam-WriteOwner-AuditGPO-to-DA |
| `GRP-IT-Operations` | IT Ops | ITOps-GPO-Write-to-DC-OU, AppSupport-DBAccess-ITOps-Circular-Nesting, ITOps-Controls-Support-and-Backup-Groups |
| `GRP-Marketing-Users` | Marketing staff | SharePoint-WriteDACL-to-Tier0 |
| `GRP-Dev-Users` | Developers (~40) | Developer-RBCD-PaymentServer, CertTemplate-ESC4-WriteDACL, Developers-WriteDACL-SoftwareDeployGPO |
| `GRP-Finance-Admins` | Finance admin (3) | Helpdesk-Resets-CFO-Password, FinanceAdmins-Write-FinanceSoftwareGPO |
| `GRP-Branch-Admins` | Branch office admins | Operations-Deep-Nesting-to-BuiltinAdmin |
| `GRP-Branch-Managers-BR1` | Branch managers | BranchManager-Resets-ATM-ServiceAccount |
| `GRP-HR-Managers` | HR managers | HR-Manager-Controls-IT-Users |
| `GRP-App-Owners` | Application managers | AppManager-Controls-AllAppServers |
| `GRP-SCCM-Admins` | SCCM admins (4) | SCCM-Admins-FullControl-HardeningGPO |
| `GRP-Vendor-IT-Support` | External vendor IT | Contractor-Group-Chain-to-DCSync |
| `GRP-Vendor-Network` | Network vendor | NetworkVendor-Writes-VPNConfigGPO |
| `GRP-Vendor-Monitoring` | Monitoring vendor | Splunk-Contractor-to-Monitoring-Infra |
| `GRP-PKI-Operators` | PKI ops | PKI-Shadow-Credentials-on-DC |
| `GRP-HR-IT-Liaison` | HR IT liaisons | HR-Liaison-RBCD-on-HRServers |
| `GRP-Workstation-Admins-HQ` | HQ workstation admins | Workstation-Session-Hop-to-DA |
| `GRP-App-Support` | App support | AppSupport-DBAccess-ITOps-Circular-Nesting |
| `GRP-Database-ReadAccess` | DB read access | AppSupport-DBAccess-ITOps-Circular-Nesting |
| `GRP-Backup-Operators` | Backup operators | ITOps-Controls-Support-and-Backup-Groups |
| `GRP-Directory-Replication` | Custom DCSync group | Contractor-Group-Chain-to-DCSync |

### Key GPOs (Attack Path Targets)

| Name | Linked To | Attacked Via |
|---|---|---|
| `GPO-SEC-AuditPolicy` | OU=Tier 0 (DCs) | SecurityTeam-WriteOwner-AuditGPO-to-DA |
| `GPO-Tier0-SoftwareDeployment` | OU=Domain Controllers | ITOps-GPO-Write-to-DC-OU |
| `GPO-APP-BranchKiosk` | OU=Kiosk Terminals | Contractor-Owns-Kiosk-GPO |
| `GPO-APP-SoftwareDeploy` | Dev + HQ Workstations | Developers-WriteDACL-SoftwareDeployGPO |
| `GPO-APP-FinanceSoftware` | OU=Finance | FinanceAdmins-Write-FinanceSoftwareGPO |
| `GPO-SEC-VPNConfig` | All Workstations | NetworkVendor-Writes-VPNConfigGPO |
| `GPO-SEC-PasswordPolicy` | Domain Root | Helpdesk-WriteOwner-PasswordPolicyGPO |
| `GPO-SEC-WorkstationHardening` | All Workstations + Kiosks | SCCM-Admins-FullControl-HardeningGPO |
| `GPO-SEC-DCLogonBanner` | OU=Domain Controllers | OrphanedDA-GenericWrite-DCLogonBannerGPO |

---

## Choke Points (Convergent Attack Paths)

These are nodes where fixing a single object eliminates multiple independent attack paths. See [05 - Convergent Paths](05-convergent-paths-and-choke-points.md) for full diagrams.

| Choke Point | Type | Paths Through It | Fix |
|---|---|---|---|
| `m.chen-t1adm` | User (T1 Admin) | 4 paths to DA | Remove from Domain Admins |
| `GRP-Server-SQL-Admins` | Group | 3 paths to all SQL servers | Fix ownership + ACLs + membership |
| `APP-PAYMENT-01` | Computer | 3 paths to payment system | Fix ACLs (GenericWrite, GenericAll, ownership) |
| `svc_monitoring_prod` | Service Account | 3 paths to password resets | Remove from GRP-Helpdesk-L2 |
| `WKS-HQ-00142` | Computer | 3 paths to DA (via sessions) | Clear sessions + enforce tiered admin |
| `GPO-SEC-WorkstationHardening` | GPO | 2 paths to 2,800 machines | Fix GPO ACLs |

## Multi-Path IT Admins

Users appearing across 3+ attack paths, making them high-value targets:

| User | Paths | Highest Impact |
|---|---|---|
| `m.chen-t1adm` (Tier 1 DBA) | 5 | Domain Admin (DA membership + sessions on 2+ servers) |
| `d.kowalski-t1adm` (Tier 1 App) | 4 | Tier 0 + Tier 2 mass (WriteDACL Tier 0 + GPO write) |
| `l.fernandez` (IT Security) | 4 | DA + all SQL servers (security team over-access) |
| `j.morrison-t0adm` (IT Director T0) | 3 | Domain Admin (sessions on Tier 2 workstations) |
| `a.brooks` (Helpdesk L1) | 3 | DA via session chain (broad Tier 2 + LAPS on servers) |
| `r.nakamura-t1adm` (Tier 1 Web) | 3 | GRP-IT-Users modification (sessions on 3 servers) |
| `ext_accenture_rsingh` (Contractor) | 3 | DCSync (vendor nesting into AD Monitoring) |

---

## Next Steps

1. Review and approve this strategy
2. Build the Python dataset generator (see doc 04, Implementation Approach)
3. Generate the dataset
4. Validate all 51 attack paths are traversable in BloodHound CE
5. Write companion analysis showing how the project's risk scoring notebook detects these paths
