@echo off
setlocal
cd /d "%~dp0"
if exist dist rmdir /s /q dist
.venv_win\Scripts\pyinstaller.exe --clean --noconfirm 10kk.spec || exit /b 1
if not exist dist\assets mkdir dist\assets
copy /Y src\assets\calibration.json dist\assets\ >nul
copy /Y src\assets\tiles.json dist\assets\ >nul
echo Built: dist\10kk.exe
endlocal
