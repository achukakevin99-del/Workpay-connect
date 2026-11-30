# Project Report: WorkPay Connect

## Abstract
WorkPay Connect is a web application prototype that helps employers, job seekers, freelancers and small businesses in Kenya organise employment documents and payment records. It combines a hiring checklist and contract drafting tool, an invoicing and payment tracking tool, and a question-and-answer assistant in English and Kiswahili. It is built with Flask, Bootstrap 5 and a relational database.

## Problem statement
Small employers and independent workers may lack easy access to plain-language employment information and may keep contracts, documents and invoices in scattered places. This can lead to missing paperwork and unclear payment records. *Before presenting, support this statement with your own survey, interviews or published research; none was carried out for this document.*

## Objectives
1. Give employers a structured checklist and contract draft for each hire.
2. Help users create invoices and payment requests and track balances.
3. Provide sourced employment information in English and Kiswahili.
4. Protect each user's records with authentication and role-based access.

## Proposed solution
- **Hiring Compliance Copilot:** employee form, readiness checklist, separate foreign-national checklist, document upload, contract draft (PDF), status tracking and reminders.
- **Payment Readiness Hub:** clients, invoices and payment requests, server-side calculation, PDF, statuses, manual payment records and history.
- **Multilingual Legal Assistant:** keyword matching over curated answers with source links. It is **not** a generative AI model.

## Scope
**Included:** the features above, three roles, contact/issue reporting, administrator tools.

**Not included:** eligibility decisions; legal or tax advice; M-Pesa; KRA eTIMS; sending email or SMS; password reset; email verification; tax/VAT calculation; currencies other than KES; job listings; linking a worker's account to an employer's record of them.

## System requirements
**Functional:** register and log in; manage employee records; generate checklists and contracts; create and track invoices; ask questions in two languages; administer users, issues and sources.

**Non-functional:** works on phone, tablet and desktop widths; hashed passwords; users see only their own records.

**Software:** Python 3.10+, MySQL 8.0.16+ (or SQLite for development), a modern browser, VS Code. Internet for CDN assets and source links.

**Hardware:** any computer able to run Python and a browser.

## Future improvements
- M-Pesa: register on Safaricom's developer platform, build in the sandbox, verify callbacks server-side, reconcile against invoices, then apply to go live.
- eTIMS: review KRA's integration options and complete its onboarding and testing before claiming any tax invoice function.
- Password reset and email verification; HTTPS deployment with a production server; encrypted document storage and backups.
- Review of legal content by an advocate and of Kiswahili text by a fluent reviewer.
- A data protection assessment under Kenya's Data Protection Act before handling real personal data.
- An AI language model restricted to verified sources, with testing for wrong answers.

## Conclusion
The prototype shows employment paperwork, invoicing and bilingual information working together. It is suitable for demonstration with sample data. Real-world use needs the legal review, security review and deployment work listed above.
