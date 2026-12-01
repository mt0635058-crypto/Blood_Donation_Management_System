-- Data-preserving compatibility migration for databases created from the
-- feature/database-setup DDL that named this existing field ge_Eligibility.
-- The configured project database already uses Age_Eligibility, so this is a no-op there.
-- Select blood_donation_db before executing this file.

SET @has_old_age_column := (
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'medical_form'
      AND COLUMN_NAME = 'ge_Eligibility'
);

SET @has_age_column := (
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'medical_form'
      AND COLUMN_NAME = 'Age_Eligibility'
);

SET @age_column_migration := IF(
    @has_old_age_column = 1 AND @has_age_column = 0,
    'ALTER TABLE medical_form CHANGE COLUMN ge_Eligibility Age_Eligibility ENUM(''Yes'', ''No'') NOT NULL',
    'SELECT ''No Age_Eligibility rename required'' AS migration_status'
);

PREPARE age_column_statement FROM @age_column_migration;
EXECUTE age_column_statement;
DEALLOCATE PREPARE age_column_statement;
