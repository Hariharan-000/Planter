# Plantar Wart Prediction System

## Setup Instructions

### 1. Database Setup
1. Open XAMPP Control Panel and start **Apache** and **MySQL**.
2. Go to [http://localhost/phpmyadmin](http://localhost/phpmyadmin) in your browser.
3. Create a new database named `plantar_wart_db`.
4. Import the file `db_schema.sql` located in this directory.

### 2. Python Dependencies
Ensure your Python environment has the necessary libraries. You may need to install them:
```bash
pip install pandas numpy scikit-learn joblib xgboost
```

### 3. Running the Application
1. Open your browser and go to:
   [http://localhost/HDA/PlantarWartPrediction/](http://localhost/HDA/PlantarWartPrediction/)
2. **Register** a new clinician account.
3. **Login** to access the dashboard.
4. Enter patient details to get a treatment prediction.
5. Use the "Update Outcome" page to record actual results for future analysis.

## Troubleshooting
- **Database Connection**: If you have a password set for MySQL root user, update `db_connect.php`.
- **Python Error**: If predictions fail, ensure `python` is in your Windows PATH variable and that the models are present in `src/models/`.
