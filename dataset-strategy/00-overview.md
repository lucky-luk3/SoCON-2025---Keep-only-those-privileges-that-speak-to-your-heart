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
| [02 - Attack Paths Catalog](02-attack-paths-catalog.md) | 23 attack paths across 11 categories (Kerberoast, ACL abuse, delegation, group nesting, AD CS, sessions, DCSync, GPO, trusts, LAPS, shadow admins) |
| [03 - Misconfigurations by Design](03-misconfigurations-by-design.md) | 14 misconfiguration categories with specific objects, detection guidance, and a compound heat map |
| [04 - SharpHound Output Mapping](04-sharphound-output-mapping.md) | JSON schema reference for all 7 SharpHound files, SID assignment plan, and phased data generation strategy |

---

## Key Statistics

| Metric | Value |
|---|---|
| Total users | ~2,700 |
| Total computers | ~3,200 |
| Total groups | ~350 |
| Total attack paths | 23 |
| Attack path categories | 11 |
| Misconfiguration types | 14 |
| Hops range | 1 to 5+ |
| Difficulty distribution | 7 Common, 8 Moderate, 8 Advanced |

---

## Attack Path Categories

| Category | Paths | Key Techniques |
|---|---|---|
| A: Kerberoasting | 2 | SPN cracking, service account abuse |
| B: ACL Abuse | 4 | ForceChangePassword, WriteDACL, WriteOwner, Owns |
| C: Delegation | 3 | Unconstrained, constrained, RBCD |
| D: Group Nesting | 2 | Deep nesting, circular nesting |
| E: AD CS | 2 | ESC1 (SAN), ESC4 (template ACL) |
| F: Sessions | 2 | Session hopping, RDP lateral movement |
| G: DCSync | 2 | Orphaned replication rights, group chain to DCSync |
| H: GPO Abuse | 2 | GPO write to DC OU, creator ownership |
| I: Trusts/SIDHistory | 1 | Legacy SID history from migration |
| J: LAPS | 1 | Over-delegated LAPS read rights |
| K: Shadow Admins | 2 | WriteAccountRestrictions (RBCD), AddKeyCredentialLink |

---

## Named Objects Quick Reference

### Key Users (Attack Path Participants)

| samAccountName | Role | Involved In |
|---|---|---|
| `j.morrison` / `j.morrison-t0adm` | IT Director | F1 (session on CFO workstation) |
| `j.patel` | IT Helpdesk | A1 (entry point for Kerberoast chain) |
| `a.johnson` | Helpdesk L2 | B1 (password reset on CFO) |
| `s.okafor` | Marketing Analyst | B2 (WriteDACL chain start) |
| `c.whitfield` | CFO | B1, F1 (target of helpdesk, session hop) |
| `t.blackwell` | CEO | M03 (helpdesk can reset password) |
| `l.fernandez` | IT Security Analyst | B4 (WriteOwner on audit GPO) |
| `m.chen-t1adm` | Tier 1 DBA Admin | A1 (T1 admin in DA) |
| `r.nakamura-t1adm` | Tier 1 Web Admin | A2, M12 (GenericWrite on IT group) |
| `d.kowalski-t1adm` | Tier 1 App Admin | B2 (WriteDACL on Tier 0) |
| `a.brooks` | Helpdesk L1 | F1 (workstation admin, session hop start) |
| `p.nguyen` | IT Support | F2 (RDP chain) |
| `m.cohen-t1adm` | Branch IT Admin | F2 (RDP lateral movement) |
| `r.martinez` | Operations Manager | D1 (deep nesting to BUILTIN\Admins) |
| `e.singh` | Developer | C3 (GenericWrite for RBCD) |
| `k.tanaka` | Developer | E2 (WriteDACL on cert template) |
| `b.rossi` | Former contractor (disabled) | H2 (owns kiosk GPO) |
| `d.park` | Former DBA (disabled) | M08 (still in Oracle Admins) |
| `m.petrov` | Regular user | M12 (adminCount orphan) |

### Key Service Accounts

| samAccountName | Issue | Path |
|---|---|---|
| `svc_sqlserver_reporting` | Kerberoastable, PwdNeverExpires | A1 |
| `svc_iis_portal` | SPN, PwdNeverExpires | A2 |
| `svc_backup_agent` | Constrained deleg to DC CIFS, VPN group | C2, M05 |
| `svc_adconnect_old` | DCSync, stale, enabled | G1 |
| `svc_corebank_prod` | In SQL Admins group | F2 |
| `svc_oracle_backup` | PwdNeverExpires, weak | M13 |
| `svc_monitoring_prod` | In Helpdesk L2 group | M05 |
| `svc_oracle_finance` | OU=Finance, trigger for M01 | M01 |
| `svc_exchange_old` | adminCount orphan | M12 |

### Key Computers

| Name | Role | Path |
|---|---|---|
| `DC-HQ-01`, `DC-HQ-02` | Domain Controllers | C2, H1, K2 |
| `DC-BR1-01`, `DC-DR-01` | Domain Controllers | Various |
| `SQL-COREBANK-01` | Core Banking SQL | A1, F2 |
| `SQL-TRADING-01` | Trading SQL | B3 |
| `ORA-TRADING-01` | Oracle Trading | B3 |
| `WEB-PORTAL-01` | Customer Portal IIS | A2 |
| `APP-PAYMENT-01` | Payment Processing | C3 |
| `APP-SHAREPOINT-01` | SharePoint | B2 |
| `APP-BRANCHCORE-01` | Branch Core Banking | F2, M07 |
| `APP-LEGACY-01` | Unknown legacy app | M09 |
| `FS-HQ-01` | HQ File Server | C1 (unconstrained deleg) |
| `BKP-HQ-01` | Backup Server | C2 |
| `MIB-CA-01` | Certificate Authority | E1, E2 |
| `WKS-HQ-00142` | Meeting room workstation | F1 |
| `WKS-HQ-00001` | CFO workstation | F1 |

### Key Groups

| Name | Purpose | Path |
|---|---|---|
| `GRP-Helpdesk-L1` | Helpdesk tier 1 | B1, F1, J1, M03 |
| `GRP-Helpdesk-L2` | Helpdesk tier 2 | B1, M03, M05 |
| `GRP-Server-SQL-Admins` | SQL Server admins | A1, B3 |
| `GRP-Oracle-Admins` | Oracle DB admins | M01 |
| `GRP-IT-Users` | All IT staff | E1 |
| `GRP-IT-Security` | Security team | B4, M06 |
| `GRP-IT-Operations` | IT Ops | D2, H1 |
| `GRP-Marketing-Users` | Marketing staff | B2, M02 |
| `GRP-SharePoint-Contributors` | SharePoint contrib | B2 |
| `GRP-SharePoint-Admins` | SharePoint admin | B2 |
| `GRP-Server-Web-Admins` | Web server admins | A2 |
| `GRP-Server-App-Admins` | App server admins | B2 |
| `GRP-Branch-Admins` | Branch office admins | D1, M07 |
| `GRP-ATM-Management` | ATM managers | D1, M07 |
| `GRP-Server-Operations` | Server ops | D1 |
| `GRP-Server-All-Admins` | All server admins | D1 |
| `GRP-Dev-Users` | Developers | C3, E2 |
| `GRP-Workstation-Admins-HQ` | HQ workstation admins | F1 |
| `GRP-Vendor-IT-Support` | External vendor IT | G2, M04 |
| `GRP-AD-Monitoring` | AD monitoring | G2 |
| `GRP-Directory-Replication` | Custom DCSync group | G2 |
| `GRP-PKI-Operators` | PKI ops | K2 |
| `GRP-HR-IT-Liaison` | HR IT liaisons | K1 |
| `GRP-Executives` | C-suite | B1, F1 |
| `GRP-Finance-Admins` | Finance admin | B1 |
| `GRP-VPN-FullAccess` | VPN full access | M05 |
| `GRP-App-Support` | App support | D2 (circular) |
| `GRP-Database-ReadAccess` | DB read access | D2 (circular) |

---

## Next Steps

1. Review and approve this strategy
2. Build the Python dataset generator (see doc 04, Implementation Approach)
3. Generate the dataset
4. Validate all 23 attack paths are traversable in BloodHound CE
5. Write companion analysis showing how the project's risk scoring notebook detects these paths
