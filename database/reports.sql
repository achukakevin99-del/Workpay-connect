-- 1. Users by role
SELECT role, COUNT(*) AS total_users FROM users GROUP BY role;
-- 2. Invoice totals by status
SELECT status, COUNT(*) AS invoices, SUM(total) AS value FROM invoices GROUP BY status;
-- 3. Outstanding balance per invoice (drafts excluded)
SELECT i.invoice_number, i.total - COALESCE(SUM(p.amount),0) AS balance, i.due_date
FROM invoices i LEFT JOIN payments p ON p.invoice_id = i.id
WHERE i.status <> 'Draft' GROUP BY i.id, i.invoice_number, i.total, i.due_date
HAVING i.total - COALESCE(SUM(p.amount),0) > 0 ORDER BY i.due_date;
-- 4. Overdue invoices
SELECT invoice_number, total, due_date FROM invoices
WHERE status IN ('Sent','Pending','Overdue') AND due_date < CURRENT_DATE;
-- 5. Missing compliance items per employee
SELECT e.full_name, COUNT(*) AS missing_items FROM employees e
JOIN compliance_checklists c ON c.employee_id = e.id
WHERE c.status = 'Missing' GROUP BY e.id, e.full_name;
-- 6. Work authorizations by expiry date
SELECT e.full_name, w.permit_class, w.expiry_date FROM work_authorizations w
JOIN employees e ON e.id = w.employee_id WHERE w.expiry_date IS NOT NULL ORDER BY w.expiry_date;
