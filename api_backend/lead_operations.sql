CREATE TABLE IF NOT EXISTS lead_notifications (
 reference_code VARCHAR(24) NOT NULL,
 kind VARCHAR(12) NOT NULL,
 attempts SMALLINT UNSIGNED NOT NULL DEFAULT 0,
 due_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 sent_at TIMESTAMP NULL,
 failed_at TIMESTAMP NULL,
 PRIMARY KEY (reference_code, kind),
 KEY delivery_queue (sent_at, failed_at, due_at)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lead_feedback (
 reference_code VARCHAR(24) PRIMARY KEY,
 first_response_at TIMESTAMP NULL,
 stage VARCHAR(16) NOT NULL DEFAULT 'responded',
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
