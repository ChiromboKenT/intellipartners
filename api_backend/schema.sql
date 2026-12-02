-- Bootstrap for empty databases only. Afrihost already has audit_requests.
CREATE TABLE IF NOT EXISTS audit_requests (
 id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 reference_code VARCHAR(24) NOT NULL UNIQUE,
 created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
 full_name VARCHAR(120) NOT NULL,
 work_email VARCHAR(160) NOT NULL,
 company VARCHAR(160) NOT NULL,
 role_title VARCHAR(120),
 workflow_type VARCHAR(100) NOT NULL,
 monthly_volume VARCHAR(60),
 message TEXT NOT NULL,
 roi_snapshot LONGTEXT COLLATE utf8mb4_bin,
 ip_hash CHAR(64) NOT NULL,
 status ENUM('new','contacted','archived') DEFAULT 'new'
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
