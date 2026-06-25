<?php
session_start();
require_once '../backend/db_connect.php';

if (!isset($_SESSION['user_id'])) {
    header("Location: login.php");
    exit();
}

$update_msg = '';
$selected_patient = null;

// Handle Update Request
if ($_SERVER["REQUEST_METHOD"] == "POST" && isset($_POST['update_outcome'])) {
    try {
        $outcome_id = $_POST['outcome_id'];
        $actual_treatment = $_POST['actual_treatment'];
        $sessions_count = (int) $_POST['sessions_count'];
        $is_cured = (int) $_POST['is_cured'];
        $recurrence = (int) $_POST['recurrence'];

        $stmt = $pdo->prepare("UPDATE treatment_outcomes SET 
            actual_treatment = ?, 
            sessions_count = ?, 
            is_cured = ?, 
            recurrence = ?,
            outcome_date = NOW()
            WHERE id = ?");

        $stmt->execute([$actual_treatment, $sessions_count, $is_cured, $recurrence, $outcome_id]);
        $update_msg = "Treatment outcome updated successfully!";
    } catch (Exception $e) {
        $update_msg = "Error updating outcome: " . $e->getMessage();
    }
}

// Handle Selection (View Details)
if (isset($_GET['view_patient_id'])) {
    $stmt = $pdo->prepare("
        SELECT p.*, t.id as outcome_id, t.suggested_treatment, t.actual_treatment, t.is_cured, t.sessions_count, t.recurrence, t.outcome_date
        FROM patients p 
        LEFT JOIN treatment_outcomes t ON p.id = t.patient_id 
        WHERE p.id = ? AND p.created_by = ?
    ");
    $stmt->execute([$_GET['view_patient_id'], $_SESSION['user_id']]);
    $selected_patient = $stmt->fetch();
}

// Fetch All Users Patients for List
$filter_status = $_GET['filter_status'] ?? 'all';
$filter_search = $_GET['filter_search'] ?? '';

$query = "
    SELECT p.*, t.id as outcome_id, t.suggested_treatment, t.is_cured, t.outcome_date 
    FROM patients p 
    LEFT JOIN treatment_outcomes t ON p.id = t.patient_id 
    WHERE p.created_by = ?
";
$params = [$_SESSION['user_id']];

if ($filter_status === 'pending') {
    $query .= " AND t.outcome_date IS NULL";
} elseif ($filter_status === 'completed') {
    $query .= " AND t.outcome_date IS NOT NULL";
}

if (!empty($filter_search)) {
    $query .= " AND (p.patient_code LIKE ? OR p.official_id LIKE ? OR p.patient_name LIKE ? OR p.wart_type LIKE ?)";
    $params[] = "%$filter_search%";
    $params[] = "%$filter_search%";
    $params[] = "%$filter_search%";
    $params[] = "%$filter_search%";
}

$query .= " ORDER BY p.created_at DESC";

$stmt = $pdo->prepare($query);
$stmt->execute($params);
$patients_list = $stmt->fetchAll();

?>
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <title>My Patients - Plantar Wart Prediction</title>
    <link rel="stylesheet" href="css/style.css">
    <style>
        .filters {
            display: grid;
            grid-template-columns: 1fr auto auto;
            gap: 1rem;
            margin-bottom: 2rem;
            align-items: center;
        }

        .patient-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
        }

        .patient-table th,
        .patient-table td {
            text-align: left;
            padding: 1rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }

        .patient-table th {
            color: #94a3b8;
            font-weight: 500;
        }

        .badge {
            padding: 0.25rem 0.5rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 600;
        }

        .badge-pending {
            background: rgba(253, 186, 116, 0.2);
            color: #fdba74;
        }

        .badge-success {
            background: rgba(134, 239, 172, 0.2);
            color: #86efac;
        }

        .badge-neutral {
            background: rgba(148, 163, 184, 0.2);
            color: #94a3b8;
        }

        .action-btn {
            padding: 0.5rem 1rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 6px;
            color: white;
            text-decoration: none;
            transition: all 0.2s;
        }

        .action-btn:hover {
            background: rgba(255, 255, 255, 0.2);
        }
    </style>
</head>

<body>
    <nav class="navbar glass-panel">
        <div class="container nav-content">
            <div class="logo">HDA Clinician</div>
            <div class="nav-links">
                <a href="dashboard.php">Prediction</a>
                <a href="outcome.php" class="active">Update Outcome</a>
                <a href="../backend/logout.php">Logout</a>
            </div>
        </div>
    </nav>

    <div class="container">
        <!-- List View -->
        <?php if (!$selected_patient): ?>
            <div class="glass-panel animate-fade-in" style="padding: 2rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <h1>Patient Registry</h1>
                    <a href="dashboard.php" class="btn btn-primary" style="font-size: 0.9rem;">+ New Prediction</a>
                </div>

                <form method="GET" class="filters">
                    <input type="text" name="filter_search" placeholder="Search by Code or Type..."
                        value="<?php echo htmlspecialchars($filter_search); ?>" style="margin-bottom: 0;">

                    <select name="filter_status" onchange="this.form.submit()" style="margin-bottom: 0;">
                        <option value="all" <?php echo $filter_status == 'all' ? 'selected' : ''; ?>>All Status</option>
                        <option value="pending" <?php echo $filter_status == 'pending' ? 'selected' : ''; ?>>Pending Review
                        </option>
                        <option value="completed" <?php echo $filter_status == 'completed' ? 'selected' : ''; ?>>Completed
                        </option>
                    </select>
                </form>

                <?php if (count($patients_list) > 0): ?>
                    <table class="patient-table">
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Patient Info</th>
                                <th>Clinical Details</th>
                                <th>Suggested</th>
                                <th>Status</th>
                                <th>Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            <?php foreach ($patients_list as $row): ?>
                                <tr>
                                    <td><?php echo date('M d, Y', strtotime($row['created_at'])); ?></td>
                                    <td>
                                        <div style="font-weight: bold;">
                                            <?php echo htmlspecialchars($row['patient_name'] ?? 'N/A'); ?>
                                        </div>
                                        <div style="font-size: 0.85rem; color: #cbd5e1;">ID:
                                            <?php echo htmlspecialchars($row['official_id'] ?? '-'); ?>
                                        </div>
                                        <div style="font-size: 0.8rem; color: #64748b;">Ref:
                                            <?php echo htmlspecialchars($row['patient_code']); ?>
                                        </div>
                                    </td>
                                    <td>
                                        <div style="font-size: 0.9rem;">
                                            <?php echo htmlspecialchars($row['wart_type']); ?><br>
                                            <span style="color: #94a3b8;"><?php echo htmlspecialchars($row['location']); ?></span>
                                        </div>
                                    </td>
                                    <td><?php echo htmlspecialchars($row['suggested_treatment']); ?></td>
                                    <td>
                                        <?php if ($row['outcome_date']): ?>
                                            <span class="badge badge-success">Completed</span>
                                        <?php else: ?>
                                            <span class="badge badge-pending">Pending</span>
                                        <?php endif; ?>
                                    </td>
                                    <td>
                                        <a href="?view_patient_id=<?php echo $row['id']; ?>" class="action-btn">
                                            <?php echo $row['outcome_date'] ? 'View' : 'Update'; ?>
                                        </a>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                        </tbody>
                    </table>
                <?php else: ?>
                    <p style="text-align: center; color: #94a3b8; padding: 2rem;">No patients found.</p>
                <?php endif; ?>
            </div>
        <?php endif; ?>

        <!-- Detail/Update View -->
        <?php if ($selected_patient): ?>
            <div class="glass-panel animate-fade-in" style="padding: 2rem; position: relative;">
                <a href="outcome.php"
                    style="position: absolute; top: 2rem; right: 2rem; color: #94a3b8; text-decoration: none;">&times;
                    Close</a>

                <h2><?php echo htmlspecialchars($selected_patient['patient_name'] ?? 'Patient Details'); ?></h2>
                <p style="color: #94a3b8; margin-top: -1rem; margin-bottom: 2rem;">
                    ID: <?php echo htmlspecialchars($selected_patient['official_id'] ?? '-'); ?>
                    &bull; System Ref: <?php echo htmlspecialchars($selected_patient['patient_code']); ?>
                </p>

                <?php if ($update_msg): ?>
                    <div
                        style="background: rgba(134, 239, 172, 0.1); color: #86efac; padding: 1rem; border-radius: 8px; margin-bottom: 1rem;">
                        <?php echo $update_msg; ?>
                    </div>
                <?php endif; ?>

                <div
                    style="display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; margin-bottom: 2rem; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 2rem;">
                    <div>
                        <h4 style="margin-bottom: 1rem; color: #94a3b8;">Patient Demographics</h4>
                        <p><strong>Age:</strong> <?php echo $selected_patient['age']; ?></p>
                        <p><strong>Gender:</strong> <?php echo $selected_patient['gender']; ?></p>
                        <p><strong>Risk Factors:</strong>
                            <?php
                            $risks = [];
                            if ($selected_patient['diabetes'])
                                $risks[] = "Diabetes";
                            if ($selected_patient['immunocompromised'])
                                $risks[] = "Immuno-Comp";
                            if ($selected_patient['athlete'])
                                $risks[] = "Athlete";
                            echo !empty($risks) ? implode(", ", $risks) : "None";
                            ?>
                        </p>
                    </div>
                    <div>
                        <h4 style="margin-bottom: 1rem; color: #94a3b8;">Clinical Prediction</h4>
                        <p><strong>Condition:</strong>
                            <?php echo $selected_patient['wart_type'] . " (" . $selected_patient['location'] . ")"; ?></p>
                        <p><strong>AI Suggestion:</strong> <span
                                style="color: #fdba74;"><?php echo $selected_patient['suggested_treatment']; ?></span></p>
                    </div>
                </div>

                <h3>Update Clinical Outcome</h3>
                <p style="color: #94a3b8; margin-bottom: 1.5rem;">Please record the actual results of the treatment.</p>

                <form method="POST" action="?view_patient_id=<?php echo $selected_patient['id']; ?>">
                    <input type="hidden" name="outcome_id" value="<?php echo $selected_patient['outcome_id']; ?>">
                    <input type="hidden" name="update_outcome" value="1">

                    <div class="form-grid">
                        <div class="form-group">
                            <label>Actual Treatment Administered</label>
                            <select name="actual_treatment">
                                <option value="<?php echo $selected_patient['suggested_treatment']; ?>" selected>
                                    Suggested: <?php echo $selected_patient['suggested_treatment']; ?>
                                </option>
                                <option value="Cryotherapy" <?php echo ($selected_patient['actual_treatment'] == 'Cryotherapy') ? 'selected' : ''; ?>>Cryotherapy
                                </option>
                                <option value="Salicylic Acid" <?php echo ($selected_patient['actual_treatment'] == 'Salicylic Acid') ? 'selected' : ''; ?>>Salicylic Acid</option>
                                <option value="Laser" <?php echo ($selected_patient['actual_treatment'] == 'Laser') ? 'selected' : ''; ?>>Laser</option>
                                <option value="Immunotherapy" <?php echo ($selected_patient['actual_treatment'] == 'Immunotherapy') ? 'selected' : ''; ?>>
                                    Immunotherapy</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Number of Sessions</label>
                            <input type="number" name="sessions_count" required
                                value="<?php echo $selected_patient['sessions_count'] ?? ''; ?>">
                        </div>
                        <div class="form-group">
                            <label>Was it Cured?</label>
                            <select name="is_cured">
                                <option value="1" <?php echo ($selected_patient['is_cured'] === 1) ? 'selected' : ''; ?>>Yes,
                                    Completely Cured</option>
                                <option value="0" <?php echo ($selected_patient['is_cured'] === 0) ? 'selected' : ''; ?>>No,
                                    Failed</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Recurrence Observed?</label>
                            <select name="recurrence">
                                <option value="0" <?php echo ($selected_patient['recurrence'] === 0) ? 'selected' : ''; ?>>No
                                </option>
                                <option value="1" <?php echo ($selected_patient['recurrence'] === 1) ? 'selected' : ''; ?>>Yes
                                </option>
                            </select>
                        </div>
                    </div>

                    <div style="margin-top: 2rem; display: flex; gap: 1rem;">
                        <button type="submit" class="btn btn-primary">Save Outcome Data</button>
                        <a href="outcome.php" class="btn"
                            style="background: transparent; border: 1px solid rgba(255,255,255,0.2);">Cancel</a>
                    </div>
                </form>
            </div>
        <?php endif; ?>
    </div>
</body>

</html>