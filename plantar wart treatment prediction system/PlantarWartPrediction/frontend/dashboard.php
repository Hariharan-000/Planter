<?php
session_start();
require_once '../backend/db_connect.php';

if (!isset($_SESSION['user_id'])) {
    header("Location: login.php");
    exit();
}

// Handle Prediction Request (Merged from process_prediction.php)
if ($_SERVER["REQUEST_METHOD"] == "POST" && isset($_POST['run_prediction'])) {
    header('Content-Type: application/json');
    try {
        // 1. Collect Data
        $patient_code = 'P' . str_pad(rand(1000, 9999), 4, '0', STR_PAD_LEFT);

        $data = [
            'patient_name' => $_POST['patient_name'],
            'official_id' => $_POST['official_id'],
            'Age' => (int) $_POST['Age'],
            'Gender' => $_POST['Gender'],
            'Athlete' => (int) $_POST['Athlete'],
            'Diabetes' => (int) $_POST['Diabetes'],
            'Immune_Status' => $_POST['Immune_Status'],
            'Immunocompromised' => (int) $_POST['Immunocompromised'],
            'Pain_Score' => (int) $_POST['Pain_Score'],
            'Adherence_Score' => (int) $_POST['Adherence_Score'],
            'Wart_Type' => $_POST['Wart_Type'],
            'Location' => $_POST['Location'],
            'Wart_Size_mm' => (float) $_POST['Wart_Size_mm'],
            'Wart_Count' => (int) $_POST['Wart_Count'],
            'Duration_Weeks' => (int) $_POST['Duration_Weeks'],
            'Mosaic' => (int) $_POST['Mosaic'],
            'Prior_Salicylic' => (int) $_POST['Prior_Salicylic'],
            'Prior_Cryotherapy' => (int) $_POST['Prior_Cryotherapy'],
            'Prior_Laser' => (int) $_POST['Prior_Laser'],
            'Prior_Immunotherapy' => (int) $_POST['Prior_Immunotherapy'],
        ];

        // 2. Insert into Patients Table
        $stmt = $pdo->prepare("INSERT INTO patients 
            (patient_code, patient_name, official_id, age, gender, athlete, diabetes, immune_status, immunocompromised, 
            pain_score, adherence_score, wart_type, location, wart_size_mm, wart_count, 
            duration_weeks, mosaic, prior_salicylic, prior_cryotherapy, prior_laser, prior_immunotherapy, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)");

        $stmt->execute([
            $patient_code,
            $data['patient_name'],
            $data['official_id'],
            $data['Age'],
            $data['Gender'],
            $data['Athlete'],
            $data['Diabetes'],
            $data['Immune_Status'],
            $data['Immunocompromised'],
            $data['Pain_Score'],
            $data['Adherence_Score'],
            $data['Wart_Type'],
            $data['Location'],
            $data['Wart_Size_mm'],
            $data['Wart_Count'],
            $data['Duration_Weeks'],
            $data['Mosaic'],
            $data['Prior_Salicylic'],
            $data['Prior_Cryotherapy'],
            $data['Prior_Laser'],
            $data['Prior_Immunotherapy'],
            $_SESSION['user_id']
        ]);

        $patient_id = $pdo->lastInsertId();

        // 3. Call Python API
        // Remove name/id from data sent to Python as the model doesn't expect them
        $model_input = $data;
        unset($model_input['patient_name']);
        unset($model_input['official_id']);

        $json_input = json_encode($model_input);
        $temp_file = tempnam(sys_get_temp_dir(), 'pwp_');
        file_put_contents($temp_file, $json_input);

        $python_script = __DIR__ . "/../backend/ml_api/prediction/predict_single_json.py";
        $command = "python \"$python_script\" \"$temp_file\" 2>&1";

        $output = shell_exec($command);

        if (file_exists($temp_file)) {
            unlink($temp_file);
        }
        $result = json_decode($output, true);

        if (!$result || isset($result['error'])) {
            throw new Exception("Prediction Engine Error: " . ($result['error'] ?? $output));
        }

        // 4. Save Outcome
        $stmt = $pdo->prepare("INSERT INTO treatment_outcomes 
            (patient_id, suggested_treatment, predicted_success_probability) VALUES (?, ?, ?)");
        $stmt->execute([
            $patient_id,
            $result['suggested_treatment'],
            $result['predicted_success_probability']
        ]);

        echo json_encode(array_merge(['patient_code' => $patient_code], $result));
        exit; // Stop executing the rest of the HTML

    } catch (Exception $e) {
        http_response_code(500);
        echo json_encode(['error' => $e->getMessage()]);
        exit;
    }
}
?>
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <title>Dashboard - Plantar Wart Prediction</title>
    <link rel="stylesheet" href="css/style.css">
</head>

<body>
    <nav class="navbar glass-panel">
        <div class="container nav-content">
            <div class="logo">HDA Clinician</div>
            <div class="nav-links">
                <a href="dashboard.php" class="active">Prediction</a>
                <a href="outcome.php">Update Outcome</a>
                <a href="../backend/logout.php">Logout</a>
            </div>
        </div>
    </nav>

    <div class="container dashboard-grid">
        <div class="sidebar glass-panel">
            <div style="padding: 1.5rem;">
                <h3>History</h3>
                <p>Recent predictions will appear here.</p>
                <a href="outcome.php" style="color: #86efac; text-decoration: none;">View All Patients &rarr;</a>
            </div>
        </div>

        <div class="main-content">
            <div class="glass-panel" style="padding: 2rem;">
                <h1>New Patient Assessment</h1>
                <p>Enter patient details to predict the optimal treatment plan.</p>

                <form id="predictionForm">
                    <input type="hidden" name="run_prediction" value="1">

                    <h3>Patient Identity</h3>
                    <div class="form-grid" style="margin-bottom: 2rem;">
                        <div class="form-group">
                            <label>Patient Name</label>
                            <input type="text" name="patient_name" required placeholder="e.g. John Doe">
                        </div>
                        <div class="form-group">
                            <label>Patient ID (Hospital/MRN)</label>
                            <input type="text" name="official_id" required placeholder="e.g. MRN-2024-55">
                        </div>
                    </div>

                    <h3>Clinical Data</h3>
                    <div class="form-grid">
                        <div class="form-group">
                            <label>Age</label>
                            <input type="number" name="Age" required min="1" max="100">
                        </div>
                        <div class="form-group">
                            <label>Gender</label>
                            <select name="Gender">
                                <option value="Male">Male</option>
                                <option value="Female">Female</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Athlete?</label>
                            <select name="Athlete">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Diabetes?</label>
                            <select name="Diabetes">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Immune Status</label>
                            <select name="Immune_Status">
                                <option value="Normal">Normal</option>
                                <option value="Compromised">Compromised</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Immunocompromised Flag</label>
                            <select name="Immunocompromised">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Pain Score (0-10)</label>
                            <input type="number" name="Pain_Score" min="0" max="10" required>
                        </div>
                        <div class="form-group">
                            <label>Adherence Score (0-10)</label>
                            <input type="number" name="Adherence_Score" min="0" max="10" required>
                        </div>
                        <div class="form-group">
                            <label>Wart Type</label>
                            <select name="Wart_Type">
                                <option value="Common">Common</option>
                                <option value="Plantar">Plantar</option>
                                <option value="Mosaic">Mosaic</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Location</label>
                            <select name="Location">
                                <option value="Heel">Heel</option>
                                <option value="Forefoot">Forefoot</option>
                                <option value="Toe">Toe</option>
                                <option value="Multiple">Multiple</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Wart Size (mm)</label>
                            <input type="number" name="Wart_Size_mm" step="0.1" required>
                        </div>
                        <div class="form-group">
                            <label>Wart Count</label>
                            <input type="number" name="Wart_Count" required>
                        </div>
                        <div class="form-group">
                            <label>Duration (Weeks)</label>
                            <input type="number" name="Duration_Weeks" required>
                        </div>
                        <div class="form-group">
                            <label>Mosaic Pattern?</label>
                            <select name="Mosaic">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                    </div>

                    <h3 style="margin-top: 2rem;">Prior Treatments</h3>
                    <div class="form-grid">
                        <div class="form-group">
                            <label>Salicylic Acid</label>
                            <select name="Prior_Salicylic">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Cryotherapy</label>
                            <select name="Prior_Cryotherapy">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Laser</label>
                            <select name="Prior_Laser">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Immunotherapy</label>
                            <select name="Prior_Immunotherapy">
                                <option value="0">No</option>
                                <option value="1">Yes</option>
                            </select>
                        </div>
                    </div>

                    <button type="submit" class="btn btn-primary" style="margin-top: 2rem; width: 100%;">Run Prediction
                        Analysis</button>
                </form>

                <div id="resultsArea" style="display: none;">
                    <div class="result-card animate-fade-in">
                        <h3>Recommended Treatment</h3>
                        <div id="predTreatment" style="font-size: 2rem; color: #fff;"></div>

                        <div class="probability-meter" id="predProb"></div>

                        <div
                            style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: 1rem; text-align: left;">
                            <div class="glass-panel" style="padding: 1rem; background: rgba(0,0,0,0.2);">
                                <small>Patient Code</small>
                                <div id="patientCode" style="font-weight: bold; font-size: 1.2rem;"></div>
                            </div>
                            <div class="glass-panel" style="padding: 1rem; background: rgba(0,0,0,0.2);">
                                <small>Recovery Time</small>
                                <div id="recovTime" style="font-weight: bold; font-size: 1.2rem;"></div>
                            </div>
                            <div class="glass-panel" style="padding: 1rem; background: rgba(0,0,0,0.2);">
                                <small>Recurrence Risk</small>
                                <div id="recurProb" style="font-weight: bold; font-size: 1.2rem;"></div>
                            </div>
                            <div class="glass-panel" style="padding: 1rem; background: rgba(0,0,0,0.2);">
                                <small>Age Group</small>
                                <div id="ageGroup" style="font-weight: bold; font-size: 1.2rem;"></div>
                            </div>
                        </div>
                        <p style="margin-top: 1rem;">Data saved to database.</p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        document.getElementById('predictionForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const btn = e.target.querySelector('button');
            const originalText = btn.innerText;
            btn.innerText = 'Calculating...';
            btn.disabled = true;

            const formData = new FormData(e.target);

            try {
                // Now posting to the same page (dashboard.php)
                const response = await fetch('dashboard.php', {
                    method: 'POST',
                    body: formData
                });
                const data = await response.json();

                if (data.error) {
                    alert('Error: ' + data.error);
                } else {
                    document.getElementById('resultsArea').style.display = 'block';
                    document.getElementById('predTreatment').innerText = data.suggested_treatment;
                    document.getElementById('predProb').innerText = (data.predicted_success_probability * 100).toFixed(1) + '% Success Rate';
                    document.getElementById('patientCode').innerText = data.patient_code;
                    document.getElementById('recovTime').innerText = data.predicted_recovery_weeks + ' weeks';
                    document.getElementById('recurProb').innerText = (data.predicted_recurrence_prob * 100).toFixed(1) + '%';
                    document.getElementById('ageGroup').innerText = data.patient_age_group_cluster || 'N/A';

                    // Scroll to result
                    document.getElementById('resultsArea').scrollIntoView({ behavior: 'smooth' });
                }
            } catch (err) {
                console.error(err);
                alert('An unexpected error occurred.');
            } finally {
                btn.innerText = originalText;
                btn.disabled = false;
            }
        });
    </script>
</body>

</html>