# Launch from the project environment that matches the bundled model.
$pin = (Select-String -Path "$PSScriptRoot/requirements.txt" -Pattern '^scikit-learn==([\w.]+)$').Matches.Groups[1].Value
Push-Location -LiteralPath $PSScriptRoot
try {
    foreach ($name in '.venv311', '.venv') {
        $python = Join-Path $PSScriptRoot "$name/Scripts/python.exe"
        if (!(Test-Path -LiteralPath $python)) { continue }
        $installed = & $python -c "from importlib.metadata import version; print(version('scikit-learn'))" 2>$null
        if ($LASTEXITCODE -eq 0 -and $installed -eq $pin) {
            Write-Host "Starting with $name (scikit-learn $pin)"
            & $python -m backend
            exit $LASTEXITCODE
        }
    }
    Write-Error @"
The bundled model requires scikit-learn $pin. From the project folder, run:
  py -3.11 -m venv .venv311
  .\.venv311\Scripts\python.exe -m pip install -r requirements.txt
  .\run.ps1
"@
    exit 1
} finally {
    Pop-Location
}
