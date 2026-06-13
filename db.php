<?php
/* InfinityFree Database Configuration
   Replace the values below with your own
*/

$host = "sqlXXX.infinityfree.com";
$user = "if0_XXXXXXX";
$pass = "YOUR_DB_PASSWORD";
$db   = "if0_XXXXXXX_database";

$conn = mysqli_connect($host, $user, $pass, $db);

if (!$conn) {
    die("Database connection failed: " . mysqli_connect_error());
}
?>
