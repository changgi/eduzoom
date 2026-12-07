@echo off
rem EduZoom 실행 스크립트 (Windows 10/11)
rem - 한글 사용자 이름·공백 경로에서도 동작하도록 인코딩과 경로를 명시한다
rem - .venv 가 없으면 만들고 requirements.txt 를 설치한 뒤 실행한다
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"

%PY% -c "import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
if errorlevel 1 (
  echo [EduZoom] Python 3.10 이상이 필요합니다. https://www.python.org/downloads/windows/
  goto :err
)

if not exist ".venv\Scripts\python.exe" (
  echo [EduZoom] 처음 실행입니다. 가상환경을 만듭니다 ...
  %PY% -m venv .venv || goto :err
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :err
)

echo [EduZoom] 시작합니다. 종료는 Ctrl+X (또는 트레이 메뉴 Quit).
".venv\Scripts\python.exe" eduzoom.py
if errorlevel 1 goto :err
endlocal
exit /b 0

:err
echo.
echo [EduZoom] 실행에 실패했습니다. 위 메시지를 확인하세요.
pause
endlocal
exit /b 1
