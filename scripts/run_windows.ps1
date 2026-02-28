param(
  [string]$EnvName="movie-agent",
  [string]$Video="",
  [string]$OutDir="out_run"
)

if ($Video -eq "") {
  Write-Host "Usage: scripts\run_windows.ps1 -EnvName movie-agent -Video C:\path\movie.mp4 -OutDir out_run"
  exit 1
}

$CondaExe1 = Join-Path $env:USERPROFILE "miniconda3\Scripts\conda.exe"
$CondaExe2 = "conda"
if (Test-Path $CondaExe1) { $CondaExe = $CondaExe1 } else { $CondaExe = $CondaExe2 }

& $CondaExe run -n $EnvName python -m src.main --video $Video --out $OutDir