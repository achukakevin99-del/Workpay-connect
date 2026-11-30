# User Manual

## Everyone
- **Register:** click Register, choose Employer or Job seeker / freelancer, fill the form, then log in.
- **Assistant:** open Assistant, choose English or Kiswahili, type or tap a question. Clear conversation deletes your saved history. Visitors' chats are not saved.
- **Contact:** use the Contact page to report a problem.

## Employers
1. Dashboard > **Add employee**. Fill the form and click **Generate checklist**.
2. Set each item's status and **Save checklist**. "Checked by employer" is your own check, not verification by the platform.
3. For a foreign national, record permit class, reference and expiry date to get reminders.
4. **Prepare contract**, fill the fields, save, **Download PDF**, and have it reviewed.
5. Update the contract status: Draft, Sent, Signed, Ended.
6. Upload PDF, PNG or JPG documents (5 MB maximum).

## Invoices and payments
1. Payments > **Clients**: save a client.
2. **New invoice or payment request**: add items and a deadline, then save the draft.
3. **Download PDF** and send it yourself. Click **Mark Sent**.
4. When money arrives, **Record payment**. This is a record only.
Drafts can be deleted. To correct a draft, delete it and create it again.

## Administrators
Activate or deactivate users, resolve issues, view invoices, payments, statistics and the activity log, and update chatbot sources. Unticking a source hides the answers that depend on it. Changing a source link does not change the answer text; that is in `backend/knowledge_base.py`.

## Troubleshooting
- "no such table": run `python backend/init_db.py --sample`.
- "Your form expired": refresh and resubmit.
- No styling or icons: check your internet connection.
