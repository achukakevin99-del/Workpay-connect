# Demonstration Script (about 7 minutes)
Prepare: fresh database with sample data, one browser window, internet on.

**1. Opening (30 s)** Home page. "WorkPay Connect brings hiring paperwork, payments and employment information together. It is a prototype and uses sample data."

**2. Employer registers (1 min)** Register as Employer, e.g. demo1@example.com. Log in. "Passwords are stored only as hashes."

**3. Compliance check (1.5 min)** Add employee: a foreign national, fixed term, 12 months. Show the two checklists. Change one item. "The system never declares anyone eligible; it shows what is missing or needs confirmation." Add a permit expiry date two weeks away.

**4. Contract (1 min)** Prepare contract with short prepared answers. Download the PDF. Point to "DRAFT FOR REVIEW". Show the reminders on the dashboard.

**5. Invoice (1 min)** Payments > add client > new invoice with two items. Show the live total, save, download PDF. Read the eTIMS notice.

**6. Worker (1.5 min)** Log out. Log in as worker@example.com. Show the overdue sample invoice, record a part payment, show totals. Open Assistant, ask a question in English, switch to Kiswahili and ask another. "Answers are curated, with source links; this is not generative AI."

**7. Admin and close (30 s)** Log in as admin@example.com. Show statistics and logs. "Next: professional review, M-Pesa and eTIMS. Neither is integrated today."

## Likely judge questions
- *Is it AI?* No. It is keyword matching over curated answers, chosen so it cannot invent law. A source-restricted language model is future work.
- *Is it legally compliant?* That has not been assessed. It organises information and flags what to confirm.
- *Does it handle M-Pesa?* No. Payments are recorded manually.
- *How is data protected?* Hashed passwords, role checks, ownership checks, CSRF protection. Encryption, HTTPS deployment and a data protection assessment are still needed.
