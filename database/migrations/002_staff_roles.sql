-- Run against the existing project database after taking a backup.
ALTER TABLE users MODIFY COLUMN user_role
    ENUM('Donor', 'Requester', 'Coordinator', 'Medical Staff') NOT NULL;
