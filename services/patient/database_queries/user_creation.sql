CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'ClinicPass';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;


SHOW GRANTS FOR 'clinic_user'@'localhost';