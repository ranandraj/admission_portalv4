SHOW DATABASES;
USE admission_portal_db;
ALTER TABLE applications
ADD COLUMN photo VARCHAR(255),
ADD COLUMN marksheet VARCHAR(255);