-- Run these commands in your SQL client (e.g., phpMyAdmin) to update the database
USE plantar_wart_db;

-- Add new columns for Name and Manual Patient ID
ALTER TABLE patients 
ADD COLUMN patient_name VARCHAR(100) AFTER id,
ADD COLUMN official_id VARCHAR(50) AFTER patient_name;

-- Make official_id indexable for searching
CREATE INDEX idx_official_id ON patients(official_id);
