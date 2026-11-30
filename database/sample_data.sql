-- SAMPLE TESTING DATA ONLY. All three accounts use the password Demo@12345.
-- Never load this on a public server. Run once, on an empty database.
USE workpay_connect;
INSERT INTO users (id,full_name,email,password_hash,role) VALUES (1,'Demo Admin','admin@example.com','scrypt:32768:8:1$uA7NEkCIzO2YNwCc$2c89015dfba370562428b4fc5377f01aaafc022b60af64c46474754ee90b84e443e591cb8d118a75c6cd22f60cadd9103f7bbb3db214f698ba049cf87b363057','admin');
INSERT INTO users (id,full_name,email,password_hash,role) VALUES (2,'Demo Employer','employer@example.com','scrypt:32768:8:1$c8VvaiWxKQ4aIzqp$55062750ac0c6f3fb282985cd4d8296ac5c0110959c16f5af55971adf191628635a819e33934bff55bd4193e5eb6730f3c25f8d804fe49b3103e5a82c96e8ef3','employer');
INSERT INTO users (id,full_name,email,password_hash,role) VALUES (3,'Demo Worker','worker@example.com','scrypt:32768:8:1$8uCKQaEN0g3guxU1$9f1b8db92488d89cfd9ce133c8cf3da13508c63308306744f12aba61e68fc49d6621abf8ec793e21e55a5c88822647c051b01469c1b34ee57ae7ce960766ecce','jobseeker');
INSERT INTO employers (id,user_id,organisation_name) VALUES (1,2,'Sample Traders Ltd');
INSERT INTO job_seekers (id,user_id,occupation) VALUES (1,3,'Freelance web designer');
INSERT INTO employees (id,employer_id,full_name,job_title,nationality,is_foreign,employment_type,start_date,salary,duration_months) VALUES (1,1,'Sample Employee','Shop Assistant','Kenyan',0,'Fixed term','2026-12-01',30000,12);
INSERT INTO compliance_checklists (employee_id,category,item,status) VALUES (1,'General','Copy of national ID or passport','Received - not checked');
INSERT INTO compliance_checklists (employee_id,category,item,status) VALUES (1,'General','Signed written contract','Missing');
INSERT INTO clients (id,user_id,name,email,phone) VALUES (1,3,'Sample Client','client@example.com','0700000000');
INSERT INTO invoices (id,user_id,client_id,invoice_number,business_name,invoice_date,due_date,total,status) VALUES (1,3,1,'INV-3-0001','Demo Web Studio','2026-11-01','2026-11-15',15000,'Sent');
INSERT INTO invoice_items (invoice_id,description,quantity,unit_price,line_total) VALUES (1,'Website design',1,15000,15000);
INSERT INTO payments (invoice_id,amount,method,reference,paid_on) VALUES (1,5000,'M-Pesa (recorded manually)','SAMPLE','2026-11-10');
INSERT INTO notifications (user_id,message) VALUES (3,'Sample notification: welcome to WorkPay Connect.');
