# Design

## System architecture
```mermaid
flowchart LR
  U[Browser: Bootstrap + JavaScript] -->|HTTP| F[Flask app]
  F --> S[Security: sessions, CSRF, roles]
  S --> M1[Compliance] & M2[Payments] & M3[Assistant] & M4[Admin]
  M1 & M2 & M3 & M4 --> DB[(MySQL / SQLite)]
  M1 --> FS[Private upload folder]
  M1 & M2 --> PDF[ReportLab PDF]
  M3 --> KB[Curated knowledge base]
```

## Database design
The 14 requested tables, plus `documents`, `reported_issues` and `knowledge_sources` for uploads, issue review and source management.

```mermaid
erDiagram
  users ||--o| employers : has
  users ||--o| job_seekers : has
  employers ||--o{ employees : records
  employees ||--o| employment_contracts : has
  employees ||--o{ compliance_checklists : has
  employees ||--o| work_authorizations : has
  employees ||--o{ documents : has
  users ||--o{ clients : owns
  users ||--o{ invoices : issues
  clients ||--o{ invoices : billed
  invoices ||--|{ invoice_items : contains
  invoices ||--o{ payments : receives
  users ||--o{ chatbot_messages : sends
  users ||--o{ notifications : receives
  users |o--o{ admin_logs : generates
```
`reported_issues` and `knowledge_sources` stand alone. `admin_logs` stores activity for all users.

## Use case diagram
```mermaid
flowchart LR
  E((Employer)) --> A([Manage employees and checklists])
  E --> B([Draft contracts])
  E --> C([Invoice and track payments])
  W((Job seeker / freelancer)) --> C
  W --> D([Ask employment questions])
  E --> D
  V((Visitor)) --> D
  V --> R([Register / contact])
  X((Administrator)) --> G([Manage users and issues])
  X --> H([Monitor invoices, sources, statistics])
```

## Data flow diagram (level 1)
```mermaid
flowchart TD
  Emp[Employer] -->|employee details| P1((1 Compliance))
  P1 -->|checklist, contract| Emp
  P1 <--> D1[(Employee data)]
  Usr[Worker or business] -->|client, items, payments| P2((2 Payments))
  P2 -->|PDF, balances| Usr
  P2 <--> D2[(Invoice data)]
  Any[Any user] -->|question| P3((3 Assistant))
  P3 -->|answer, source| Any
  P3 <--> D3[(Sources and chat)]
  Adm[Administrator] -->|changes| P4((4 Administration))
  P4 <--> D1 & D2 & D3
```
Process 4 reads counts and billing summaries; it does not open employee files.

## Invoice status rules
Draft > Sent or Pending (user) > Pending (part payment) > Paid (fully paid by recorded payments). Sent or Pending past the deadline is shown as Overdue. Drafts are excluded from totals.
