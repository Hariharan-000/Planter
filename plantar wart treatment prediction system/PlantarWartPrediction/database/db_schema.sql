CREATE DATABASE IF NOT EXISTS plantar_wart_db;
USE plantar_wart_db;

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'clinician') DEFAULT 'clinician',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- --------------------------------------------------------

--
-- Table structure for table `patients`
--
-- Stores patient demographics and wart characteristics used for prediction
--

CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_code VARCHAR(20) UNIQUE NOT NULL, -- Logical ID like P0001
    age INT NOT NULL,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    athlete TINYINT(1) DEFAULT 0,
    diabetes TINYINT(1) DEFAULT 0,
    immune_status VARCHAR(50) DEFAULT 'Normal',
    immunocompromised TINYINT(1) DEFAULT 0,
    pain_score INT DEFAULT 0,
    adherence_score INT DEFAULT 0,
    wart_type VARCHAR(50),
    location VARCHAR(50),
    wart_size_mm FLOAT,
    wart_count INT,
    duration_weeks INT,
    mosaic TINYINT(1) DEFAULT 0,
    
    -- Prior Treatments History
    prior_salicylic TINYINT(1) DEFAULT 0,
    prior_cryotherapy TINYINT(1) DEFAULT 0,
    prior_laser TINYINT(1) DEFAULT 0,
    prior_immunotherapy TINYINT(1) DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INT,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- --------------------------------------------------------

--
-- Table structure for table `treatment_outcomes`
--
-- Stores the predicted treatment, the probability, and the eventual actual outcome
--

CREATE TABLE IF NOT EXISTS treatment_outcomes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    
    -- Prediction / Assignment
    suggested_treatment VARCHAR(50) NOT NULL,
    predicted_success_probability FLOAT,
    
    -- Actual Outcome (to be updated later)
    actual_treatment VARCHAR(50), -- In case they chose differently from suggestion
    sessions_count INT DEFAULT NULL,
    is_cured TINYINT(1) DEFAULT NULL, -- 1 = Yes, 0 = No
    recovery_time_weeks FLOAT DEFAULT NULL,
    recurrence TINYINT(1) DEFAULT NULL, -- 1 = Yes, 0 = No
    notes TEXT,
    
    prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    outcome_date TIMESTAMP NULL,
    
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

--
-- Dumping dummy data for `users` (Optional - Password is 'password' hashed with bcrypt for demo purposes, you should change this)
--
-- INSERT INTO users (username, email, password_hash, role) VALUES 
-- ('admin', 'admin@example.com', '$2y$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', 'admin');
