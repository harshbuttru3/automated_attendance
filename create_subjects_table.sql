USE `attendance_system`;

-- Create subjects table
CREATE TABLE IF NOT EXISTS `subjects` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `semester` varchar(50) NOT NULL,
  `branch` varchar(100) NOT NULL,
  `created_at` timestamp DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_subject` (`name`, `semester`, `branch`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert common subjects for CSE
INSERT INTO `subjects` (`name`, `semester`, `branch`) VALUES
('Data Structures', '3rd', 'CSE'),
('Object Oriented Programming', '3rd', 'CSE'),
('Computer Networks', '3rd', 'CSE'),
('Database Management Systems', '3rd', 'CSE'),
('Operating Systems', '3rd', 'CSE'),
('Software Engineering', '3rd', 'CSE'),
('Web Development', '3rd', 'CSE'),
('Computer Architecture', '3rd', 'CSE'),
('Theory of Computation', '3rd', 'CSE'),
('Digital Logic Design', '3rd', 'CSE');

-- Insert common subjects for Cybersecurity
INSERT INTO `subjects` (`name`, `semester`, `branch`) VALUES
('Ethical Hacking', '3rd', 'Cybersecurity'),
('Web Application Security', '3rd', 'Cybersecurity'),
('Network Security', '3rd', 'Cybersecurity'),
('Cryptography', '3rd', 'Cybersecurity'),
('Digital Forensics', '3rd', 'Cybersecurity'),
('Security Architecture', '3rd', 'Cybersecurity'),
('Penetration Testing', '3rd', 'Cybersecurity'),
('Incident Response', '3rd', 'Cybersecurity'),
('Security Policies', '3rd', 'Cybersecurity'),
('Risk Management', '3rd', 'Cybersecurity');

-- Insert subjects for other branches
INSERT INTO `subjects` (`name`, `semester`, `branch`) VALUES
('Electronics', '3rd', 'ECE'),
('Digital Electronics', '3rd', 'ECE'),
('Signals and Systems', '3rd', 'ECE'),
('Communication Systems', '3rd', 'ECE'),
('Control Systems', '3rd', 'ECE'),
('Mechanics', '3rd', 'ME'),
('Thermodynamics', '3rd', 'ME'),
('Machine Design', '3rd', 'ME'),
('Fluid Mechanics', '3rd', 'ME'),
('Strength of Materials', '3rd', 'ME'),
('Civil Engineering', '3rd', 'CE'),
('Structural Analysis', '3rd', 'CE'),
('Transportation Engineering', '3rd', 'CE'),
('Environmental Engineering', '3rd', 'CE'),
('Information Technology', '3rd', 'IT'),
('Software Development', '3rd', 'IT'),
('Database Systems', '3rd', 'IT'),
('Web Technologies', '3rd', 'IT');

-- Show the created subjects
SELECT * FROM `subjects` ORDER BY `branch`, `name`;
