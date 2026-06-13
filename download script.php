<?php
// download_sql.php
$file = $_GET['file'] ?? '';
$allowed = [
    'supermarket_pos_1.sql',
    'supermarket_pos_2.sql',
    'supermarket_pos_3.sql',
    'supermarket_pos_4.sql',
    'supermarket_pos_5.sql',
    'supermarket_pos_6.sql',
    'supermarket_pos_7.sql',
    'supermarket_pos_8.sql',
    'supermarket_pos_9.sql',
    'supermarket_pos_10.sql'
];

if(!in_array($file,$allowed)){
    die("Invalid file.");
}

$path = __DIR__.'/sql_files/'.$file;

if(file_exists($path)){
    header('Content-Description: File Transfer');
    header('Content-Type: application/sql');
    header('Content-Disposition: attachment; filename="'.$file.'"');
    header('Expires: 0');
    header('Cache-Control: must-revalidate');
    header('Pragma: public');
    header('Content-Length: ' . filesize($path));
    readfile($path);
    exit;
}else{
    die("File not found.");
}
?>
