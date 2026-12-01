-- MySQL 8.x setup script for Client Portal & Project Management (PY-CRM-005)
CREATE DATABASE IF NOT EXISTS portal_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'portal_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON portal_db.* TO 'portal_user'@'localhost';
FLUSH PRIVILEGES;
