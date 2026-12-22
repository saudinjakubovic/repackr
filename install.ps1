$ErrorActionPreference = "Stop"

$user = "saudinjakubovic"
$repo = "repackr"
$api  = "https://api.github.com/repos/$user/$repo/releases/latest"

Write-Host "Finding latest Repackr release..." -ForegroundColor Cyan
$release = Invoke-RestMethod -Uri $api -Headers @{ "User-Agent" = "repackr" }

$asset = $release.assets | Where-Object { $_.name -eq "repackr.exe" } | Select-Object -First 1
if (-not $asset) { throw "No repackr.exe in latest release" }

Write-Host "Downloading..." -ForegroundColor Cyan
$target = "$env:LOCALAPPDATA\Repackr"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$exePath = Join-Path $target "repackr.exe"
Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $exePath -UseBasicParsing

$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut("$env:USERPROFILE\Desktop\Repackr.lnk")
$lnk.TargetPath = $exePath
$lnk.WorkingDirectory = $target
$lnk.Save()

Write-Host "Done. Repackr is on your Desktop." -ForegroundColor Green
Start-Process $exePath
