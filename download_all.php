<?php
// download_all.php

$zipFile = __DIR__ . '/sql_files/supermarket_pos_split.zip';

if (!file_exists($zipFile)) {
    die("ZIP file not found.");
}

// Optional: track downloads
$logFile = __DIR__ . '/download_log.txt';
file_put_contents($logFile, date('Y-m-d H:i:s') . " - ZIP downloaded\n", FILE_APPEND);

// Send headers to force download
header('Content-Description: File Transfer');
header('Content-Type: application/zip');
header('Content-Disposition: attachment; filename="supermarket_pos_split.zip"');
header('Expires: 0');
header('Cache-Control: must-revalidate');
header('Pragma: public');
header('Content-Length: ' . filesize($zipFile));

readfile($zipFile);
exit;
?>
