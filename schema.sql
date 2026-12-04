-- GigGuard database (MySQL)
CREATE DATABASE IF NOT EXISTS gigguard;
USE gigguard;

CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('user','admin') NOT NULL DEFAULT 'user',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE admin_rules (
  rule_id INT AUTO_INCREMENT PRIMARY KEY,
  rule_name VARCHAR(100) NOT NULL,
  pattern VARCHAR(500) NOT NULL,
  weight INT NOT NULL,
  explanation VARCHAR(255),
  is_active TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE job_offers (
  offer_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(150),
  offer_text TEXT NOT NULL,
  payment_terms TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE risk_assessments (
  assessment_id INT AUTO_INCREMENT PRIMARY KEY,
  offer_id INT NOT NULL,
  risk_score INT NOT NULL,
  readiness_score INT NOT NULL,
  risk_level ENUM('Low','Medium','High') NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (offer_id) REFERENCES job_offers(offer_id) ON DELETE CASCADE
);

CREATE TABLE risk_indicators (
  indicator_id INT AUTO_INCREMENT PRIMARY KEY,
  assessment_id INT NOT NULL,
  rule_id INT NULL,
  label VARCHAR(150) NOT NULL,
  explanation VARCHAR(255),
  FOREIGN KEY (assessment_id) REFERENCES risk_assessments(assessment_id) ON DELETE CASCADE,
  FOREIGN KEY (rule_id) REFERENCES admin_rules(rule_id) ON DELETE SET NULL
);

CREATE TABLE evidence_records (
  evidence_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  offer_id INT NULL,
  file_name VARCHAR(255) NOT NULL,
  file_path VARCHAR(255) NOT NULL,
  file_type VARCHAR(30),
  uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (offer_id) REFERENCES job_offers(offer_id) ON DELETE SET NULL
);

CREATE TABLE checklist_items (
  item_id INT AUTO_INCREMENT PRIMARY KEY,
  assessment_id INT NOT NULL,
  item_text VARCHAR(255) NOT NULL,
  is_done TINYINT(1) NOT NULL DEFAULT 0,
  FOREIGN KEY (assessment_id) REFERENCES risk_assessments(assessment_id) ON DELETE CASCADE
);

CREATE TABLE reported_patterns (
  report_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  title VARCHAR(150) NOT NULL,
  description TEXT NOT NULL,
  example_text VARCHAR(500),
  status ENUM('Pending','Approved','Rejected') NOT NULL DEFAULT 'Pending',
  admin_note VARCHAR(255),
  rule_id INT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  reviewed_at TIMESTAMP NULL,
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  FOREIGN KEY (rule_id) REFERENCES admin_rules(rule_id) ON DELETE SET NULL
);

CREATE TABLE contact_messages (
  message_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL,
  subject VARCHAR(150),
  message TEXT NOT NULL,
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO admin_rules (rule_name, pattern, weight, explanation) VALUES
('Asks you to pay first', 'registration fee|security deposit|activation fee|processing fee|pay.{0,20}(upfront|in advance)|advance fee', 35, 'Real clients do not charge freelancers to start work.'),
('Unusual payment method', 'gift card|western union|crypto|bitcoin|cheque|check deposit', 30, 'Hard-to-trace payment methods are common in scams.'),
('Moves chat off the platform', 'outside (the )?platform|off[- ]platform|telegram|whatsapp', 18, 'You lose platform protection and written proof.'),
('Work before payment', 'unpaid (trial|test|sample)|free sample|test project|pay after approval', 20, 'You may do the work and never be paid.'),
('Pay looks too good', 'guaranteed|easy money|no experience', 18, 'Unrealistic pay is a common bait.'),
('Pressure to rush', 'urgent|immediately|limited slots|today only', 10, 'Rushing stops you from checking the client.');
