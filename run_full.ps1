# Tam koşuyu başlatır; beklenmedik kesintide en fazla 5 kez yeniden dener (notebook kaldığı yerden devam eder).
# Kullanım: powershell -ExecutionPolicy Bypass -File run_full.ps1
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"
$log = Join-Path $PSScriptRoot "full_run.log"
for ($i = 1; $i -le 30; $i++) {
    cmd /c "echo ######## deneme $i  $(Get-Date -Format s) ######## >> `"$log`""
    cmd /c ".venv\Scripts\python.exe -u run_notebook_local.py full >> `"$log`" 2>&1"
    if ($LASTEXITCODE -eq 0) { cmd /c "echo ######## TAMAMLANDI $(Get-Date -Format s) >> `"$log`""; break }
    Start-Sleep -Seconds 30
}
