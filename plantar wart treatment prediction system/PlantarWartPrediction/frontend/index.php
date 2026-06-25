<?php
session_start();
if (isset($_SESSION['user_id'])) {
    header("Location: dashboard.php");
    exit();
}
?>
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Plantar Wart Prediction System</title>
    <link rel="stylesheet" href="style.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
</head>

<body>
    <div class="container" style="text-align: center; margin-top: 10vh;">
        <div class="glass-panel" style="padding: 4rem;">
            <h1 style="font-size: 3.5rem; margin-bottom: 1.5rem;">AI Treatment Predictor</h1>
            <p style="font-size: 1.25rem; margin-bottom: 3rem;">
                Advanced machine learning system for predicting the most effective plantar wart treatments.
                Designed for clinicians to optimize patient outcomes.
            </p>
            <div style="display: flex; justify-content: center; gap: 1.5rem;">
                <a href="login.php" class="btn btn-primary" style="padding: 1rem 2.5rem; font-size: 1.1rem;">Login</a>
                <a href="register.php" class="btn btn-secondary"
                    style="padding: 1rem 2.5rem; font-size: 1.1rem;">Register</a>
            </div>
        </div>
    </div>
</body>

</html>