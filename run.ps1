# EduZoom 실행 스크립트 (PowerShell 5.1+ / Windows 10·11)
#   .\run.ps1            실행 (없으면 .venv 생성 + 의존성 설치)
#   .\run.ps1 -Reinstall .venv 를 지우고 다시 설치
param([switch]$Reinstall)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$py = 'python'
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py' }
$pyArgs = @()
if ($py -eq 'py') { $pyArgs = @('-3') }

& $py @pyArgs -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)"
if ($LASTEXITCODE -ne 0) {
  Write-Host '[EduZoom] Python 3.10 이상이 필요합니다 — https://www.python.org/downloads/windows/'
  exit 1
}

$venvPy = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if ($Reinstall -and (Test-Path -LiteralPath $venvPy)) {
  Write-Host '[EduZoom] .venv 를 지우고 다시 만듭니다 ...'
  Remove-Item -LiteralPath (Join-Path $PSScriptRoot '.venv') -Recurse -Force
}

if (-not (Test-Path -LiteralPath $venvPy)) {
  Write-Host '[EduZoom] 처음 실행입니다. 가상환경을 만듭니다 ...'
  & $py @pyArgs -m venv (Join-Path $PSScriptRoot '.venv')
  if ($LASTEXITCODE -ne 0) { exit 1 }
  & $venvPy -m pip install --upgrade pip | Out-Null
  & $venvPy -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
  if ($LASTEXITCODE -ne 0) { exit 1 }
}

Write-Host '[EduZoom] 시작합니다. 종료는 Ctrl+X (또는 트레이 메뉴 Quit).'
& $venvPy (Join-Path $PSScriptRoot 'eduzoom.py')
exit $LASTEXITCODE
