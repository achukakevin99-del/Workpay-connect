-- WorkPay Connect schema (MySQL 8.0.16 or newer, so CHECK constraints are enforced)
CREATE DATABASE IF NOT EXISTS workpay_connect CHARACTER SET utf8mb4;
USE workpay_connect;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL CHECK (role IN ('admin','employer','jobseeker')),
  is_active INT NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS employers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  organisation_name VARCHAR(150) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS job_seekers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  occupation VARCHAR(150),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS employees (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employer_id INT NOT NULL,
  full_name VARCHAR(120) NOT NULL,
  job_title VARCHAR(120) NOT NULL,
  nationality VARCHAR(80) NOT NULL,
  is_foreign INT NOT NULL DEFAULT 0 CHECK (is_foreign IN (0,1)),
  employment_type VARCHAR(30) NOT NULL,
  start_date DATE NOT NULL,
  salary DECIMAL(12,2) NOT NULL CHECK (salary >= 0),
  duration_months INT NOT NULL DEFAULT 0 CHECK (duration_months >= 0),
  required_documents VARCHAR(1000),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employer_id) REFERENCES employers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS employment_contracts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employee_id INT NOT NULL UNIQUE,
  status VARCHAR(20) NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft','Sent','Signed','Ended')),
  details TEXT NOT NULL,
  end_date DATE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS compliance_checklists (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employee_id INT NOT NULL,
  category VARCHAR(30) NOT NULL CHECK (category IN ('General','Work authorization','Additional')),
  item VARCHAR(255) NOT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'Missing'
    CHECK (status IN ('Missing','Received - not checked','Checked by employer','Needs professional confirmation')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS work_authorizations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employee_id INT NOT NULL UNIQUE,
  permit_class VARCHAR(40),
  reference_number VARCHAR(80),
  expiry_date DATE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS documents (
  id INT AUTO_INCREMENT PRIMARY KEY,
  employee_id INT NOT NULL,
  original_name VARCHAR(200) NOT NULL,
  stored_name VARCHAR(80) NOT NULL UNIQUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS clients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  email VARCHAR(190) NOT NULL,
  phone VARCHAR(30),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS invoices (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  client_id INT NOT NULL,
  doc_type VARCHAR(20) NOT NULL DEFAULT 'Invoice' CHECK (doc_type IN ('Invoice','Payment request')),
  invoice_number VARCHAR(40) NOT NULL UNIQUE,
  business_name VARCHAR(150) NOT NULL,
  invoice_date DATE NOT NULL,
  due_date DATE NOT NULL,
  total DECIMAL(14,2) NOT NULL CHECK (total >= 0),
  status VARCHAR(10) NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft','Sent','Pending','Paid','Overdue')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CHECK (due_date >= invoice_date),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (client_id) REFERENCES clients(id)
);

CREATE TABLE IF NOT EXISTS invoice_items (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invoice_id INT NOT NULL,
  description VARCHAR(255) NOT NULL,
  quantity DECIMAL(10,2) NOT NULL CHECK (quantity > 0),
  unit_price DECIMAL(12,2) NOT NULL CHECK (unit_price >= 0),
  line_total DECIMAL(14,2) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS payments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  invoice_id INT NOT NULL,
  amount DECIMAL(14,2) NOT NULL CHECK (amount > 0),
  method VARCHAR(30) NOT NULL,
  reference VARCHAR(80),
  paid_on DATE NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chatbot_messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  sender VARCHAR(10) NOT NULL CHECK (sender IN ('user','bot')),
  language VARCHAR(2) NOT NULL CHECK (language IN ('en','sw')),
  message TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  message VARCHAR(300) NOT NULL,
  is_read INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS admin_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT,
  action VARCHAR(200) NOT NULL,
  ip_address VARCHAR(45),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS reported_issues (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL,
  message VARCHAR(2000) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','Resolved')),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS knowledge_sources (
  id INT AUTO_INCREMENT PRIMARY KEY,
  source_key VARCHAR(30) NOT NULL UNIQUE,
  title VARCHAR(200) NOT NULL,
  url VARCHAR(300) NOT NULL,
  last_checked DATE NOT NULL,
  is_active INT NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO knowledge_sources (source_key,title,url,last_checked)
SELECT 'employment_act','Kenya Law: Employment Act','https://new.kenyalaw.org/akn/ke/act/2007/11/eng@2024-04-26','2026-11-26' FROM (SELECT 1) AS t
WHERE NOT EXISTS (SELECT 1 FROM knowledge_sources WHERE source_key='employment_act');
INSERT INTO knowledge_sources (source_key,title,url,last_checked)
SELECT 'class_d','Immigration eFNS: Class D (Employment) requirements','https://fns.immigration.go.ke/infopack/permits/classD/','2026-11-26' FROM (SELECT 1) AS t
WHERE NOT EXISTS (SELECT 1 FROM knowledge_sources WHERE source_key='class_d');
INSERT INTO knowledge_sources (source_key,title,url,last_checked)
SELECT 'permits','Directorate of Immigration: Work Permits and Passes','https://immigration.go.ke/work-permits/','2026-11-26' FROM (SELECT 1) AS t
WHERE NOT EXISTS (SELECT 1 FROM knowledge_sources WHERE source_key='permits');
INSERT INTO knowledge_sources (source_key,title,url,last_checked)
SELECT 'etims','KRA: Learn About eTIMS','https://www.kra.go.ke/component/kra_services/service/16','2026-11-26' FROM (SELECT 1) AS t
WHERE NOT EXISTS (SELECT 1 FROM knowledge_sources WHERE source_key='etims');
