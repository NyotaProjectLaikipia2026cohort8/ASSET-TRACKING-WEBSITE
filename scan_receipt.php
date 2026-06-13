<?php>
<db_connect.php>
<!DOCTYPE>
<html>
<head>
<script>
<input type="text" id="scan" placeholder="Scan receipt barcode" autofocus>
<div id="result"></div>

<script>
document.getElementById('scan').addEventListener('keypress', async function(e){
    if(e.key==='Enter'){
        let code = this.value.trim();
        let res = await fetch('lookup_sale.php?code='+encodeURIComponent(code));
        let data = await res.json();
        if(data.error) alert(data.error);
        else document.getElementById('result').innerText = JSON.stringify(data, null, 2);
        this.value='';
    }
});
</script>
</head>
</html>